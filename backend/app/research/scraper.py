"""
Content Scraper - Extract and clean content from web pages.

This module provides web scraping capabilities for extracting documentation,
code snippets, and relevant information from search results.

Features:
- HTML to clean text extraction
- Code snippet extraction
- Documentation parsing
- JavaScript-rendered content handling (optional)
- Content cleaning and formatting
- Multiple content type support

Author: AutoCoder Development Team
Version: 1.0.0
"""

import re
from typing import List, Dict, Optional, Any, Set
from dataclasses import dataclass, field
from enum import Enum
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup, Tag


class ContentType(str, Enum):
    """Types of extracted content."""
    TEXT = "text"
    CODE = "code"
    DOCUMENTATION = "documentation"
    DISCUSSION = "discussion"
    TUTORIAL = "tutorial"


@dataclass
class CodeSnippet:
    """Extracted code snippet."""
    code: str
    language: Optional[str] = None
    description: Optional[str] = None
    source_url: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "code": self.code,
            "language": self.language,
            "description": self.description,
            "source_url": self.source_url,
        }


@dataclass
class ScrapedContent:
    """Scraped and processed content from a web page."""
    url: str
    title: str
    text_content: str
    code_snippets: List[CodeSnippet] = field(default_factory=list)
    content_type: ContentType = ContentType.TEXT
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "url": self.url,
            "title": self.title,
            "text_content": self.text_content[:500] + "..." if len(self.text_content) > 500 else self.text_content,
            "code_snippets": [cs.to_dict() for cs in self.code_snippets],
            "content_type": self.content_type.value,
            "metadata": self.metadata,
        }


class ContentScraper:
    """
    Web content scraper with intelligent extraction.

    Extracts clean text, code snippets, and structured information
    from web pages, with special handling for documentation sites
    and code repositories.
    """

    # Common code block selectors
    CODE_SELECTORS = [
        "pre code",
        "code.highlight",
        "div.highlight pre",
        "div.code pre",
        ".CodeMirror",
        "pre.prettyprint",
        "pre[class*='language-']",
    ]

    # Documentation site patterns
    DOC_SITES = [
        "docs.python.org",
        "developer.mozilla.org",
        "docs.djangoproject.com",
        "flask.palletsprojects.com",
        "fastapi.tiangolo.com",
        "react.dev",
        "vuejs.org",
    ]

    # Discussion/Q&A site patterns
    DISCUSSION_SITES = [
        "stackoverflow.com",
        "stackexchange.com",
        "reddit.com/r/",
        "github.com/issues",
        "github.com/discussions",
    ]

    def __init__(self, timeout: float = 30.0):
        """
        Initialize content scraper.

        Args:
            timeout: Request timeout in seconds
        """
        self.timeout = timeout
        self._client = httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={
                "User-Agent": "AutoCoder/1.0 (Research Bot; +https://github.com/autocoder)"
            }
        )

    async def close(self):
        """Close HTTP client."""
        await self._client.aclose()

    def _detect_content_type(self, url: str, soup: BeautifulSoup) -> ContentType:
        """
        Detect content type from URL and HTML structure.

        Args:
            url: Page URL
            soup: BeautifulSoup object

        Returns:
            Detected content type
        """
        url_lower = url.lower()

        # Check for documentation sites
        if any(doc_site in url_lower for doc_site in self.DOC_SITES):
            return ContentType.DOCUMENTATION

        # Check for discussion sites
        if any(disc_site in url_lower for disc_site in self.DISCUSSION_SITES):
            return ContentType.DISCUSSION

        # Check for tutorial indicators
        if any(word in url_lower for word in ["tutorial", "guide", "walkthrough", "howto"]):
            return ContentType.TUTORIAL

        # Check content for code blocks
        code_blocks = soup.select("pre code")
        if len(code_blocks) >= 3:
            return ContentType.TUTORIAL

        return ContentType.TEXT

    def _extract_code_snippets(self, soup: BeautifulSoup, url: str) -> List[CodeSnippet]:
        """
        Extract code snippets from page.

        Args:
            soup: BeautifulSoup object
            url: Source URL

        Returns:
            List of code snippets
        """
        snippets = []
        seen_code: Set[str] = set()

        # Try different selectors
        for selector in self.CODE_SELECTORS:
            for code_elem in soup.select(selector):
                code_text = code_elem.get_text().strip()

                # Skip empty or duplicate code
                if not code_text or code_text in seen_code:
                    continue

                # Skip very short snippets (likely not actual code)
                if len(code_text) < 10:
                    continue

                seen_code.add(code_text)

                # Try to detect language
                language = self._detect_language(code_elem, code_text)

                # Try to find description (look for nearby headings or paragraphs)
                description = self._find_code_description(code_elem)

                snippets.append(CodeSnippet(
                    code=code_text,
                    language=language,
                    description=description,
                    source_url=url,
                ))

                # Limit snippets per page
                if len(snippets) >= 20:
                    break

            if snippets:
                break  # Found snippets with this selector

        return snippets

    def _detect_language(self, code_elem: Tag, code_text: str) -> Optional[str]:
        """
        Detect programming language from code element or content.

        Args:
            code_elem: Code HTML element
            code_text: Code text content

        Returns:
            Detected language or None
        """
        # Check class attributes for language hints
        classes = code_elem.get("class", [])
        for cls in classes:
            cls_str = str(cls).lower()

            # Common patterns: language-python, lang-js, python, etc.
            for lang in ["python", "javascript", "java", "go", "rust", "typescript", "cpp", "c", "ruby", "php"]:
                if lang in cls_str:
                    return lang

        # Check parent element classes
        parent = code_elem.parent
        if parent:
            parent_classes = parent.get("class", [])
            for cls in parent_classes:
                cls_str = str(cls).lower()
                for lang in ["python", "javascript", "java", "go", "rust", "typescript"]:
                    if lang in cls_str:
                        return lang

        # Heuristic detection from code content
        if "def " in code_text or "import " in code_text or "class " in code_text and ":" in code_text:
            return "python"
        elif "function" in code_text and "{" in code_text or "const " in code_text or "let " in code_text:
            return "javascript"
        elif "public class" in code_text or "private " in code_text:
            return "java"
        elif "fn " in code_text and "->" in code_text:
            return "rust"
        elif "func " in code_text and "{" in code_text:
            return "go"

        return None

    def _find_code_description(self, code_elem: Tag) -> Optional[str]:
        """
        Find description text near code snippet.

        Args:
            code_elem: Code HTML element

        Returns:
            Description text or None
        """
        # Look for preceding heading
        prev_elem = code_elem.find_previous(["h1", "h2", "h3", "h4", "h5", "h6", "p"])

        if prev_elem:
            text = prev_elem.get_text().strip()
            if len(text) < 200:  # Reasonable description length
                return text

        return None

    def _clean_text(self, soup: BeautifulSoup) -> str:
        """
        Extract and clean text content from HTML.

        Args:
            soup: BeautifulSoup object

        Returns:
            Cleaned text content
        """
        # Remove script and style elements
        for elem in soup(["script", "style", "nav", "footer", "header", "aside"]):
            elem.decompose()

        # Get text
        text = soup.get_text()

        # Clean up whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)

        return text

    def _extract_metadata(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """
        Extract metadata from page.

        Args:
            soup: BeautifulSoup object

        Returns:
            Metadata dictionary
        """
        metadata = {}

        # Meta description
        meta_desc = soup.find("meta", attrs={"name": "description"})
        if meta_desc:
            metadata["description"] = meta_desc.get("content", "")

        # Meta keywords
        meta_keywords = soup.find("meta", attrs={"name": "keywords"})
        if meta_keywords:
            metadata["keywords"] = meta_keywords.get("content", "")

        # Open Graph data
        og_title = soup.find("meta", attrs={"property": "og:title"})
        if og_title:
            metadata["og_title"] = og_title.get("content", "")

        og_desc = soup.find("meta", attrs={"property": "og:description"})
        if og_desc:
            metadata["og_description"] = og_desc.get("content", "")

        # Author
        author = soup.find("meta", attrs={"name": "author"})
        if author:
            metadata["author"] = author.get("content", "")

        return metadata

    def _extract_stackoverflow_answer(self, soup: BeautifulSoup) -> Optional[str]:
        """
        Extract accepted or highest-voted answer from StackOverflow.

        Args:
            soup: BeautifulSoup object

        Returns:
            Answer text or None
        """
        # Look for accepted answer
        accepted = soup.find("div", class_="accepted-answer")

        if accepted:
            answer_text = accepted.find("div", class_="s-prose")
            if answer_text:
                return answer_text.get_text().strip()

        # Fallback to highest voted answer
        answers = soup.find_all("div", class_="answer")
        if answers:
            # Get vote counts and find highest
            max_votes = -1
            best_answer = None

            for answer in answers:
                vote_elem = answer.find("div", class_="js-vote-count")
                if vote_elem:
                    try:
                        votes = int(vote_elem.get_text().strip())
                        if votes > max_votes:
                            max_votes = votes
                            best_answer = answer
                    except ValueError:
                        continue

            if best_answer:
                answer_text = best_answer.find("div", class_="s-prose")
                if answer_text:
                    return answer_text.get_text().strip()

        return None

    async def scrape(self, url: str) -> Optional[ScrapedContent]:
        """
        Scrape content from URL.

        Args:
            url: URL to scrape

        Returns:
            ScrapedContent object or None if failed
        """
        try:
            response = await self._client.get(url)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Extract title
            title = ""
            title_tag = soup.find("title")
            if title_tag:
                title = title_tag.get_text().strip()

            # Detect content type
            content_type = self._detect_content_type(url, soup)

            # Extract text content
            text_content = self._clean_text(soup)

            # Special handling for StackOverflow
            if "stackoverflow.com" in url:
                so_answer = self._extract_stackoverflow_answer(soup)
                if so_answer:
                    text_content = f"{text_content}\n\n=== Accepted/Top Answer ===\n{so_answer}"

            # Extract code snippets
            code_snippets = self._extract_code_snippets(soup, url)

            # Extract metadata
            metadata = self._extract_metadata(soup)

            return ScrapedContent(
                url=url,
                title=title,
                text_content=text_content,
                code_snippets=code_snippets,
                content_type=content_type,
                metadata=metadata,
            )

        except Exception as e:
            print(f"⚠️  Scraping error for {url}: {e}")
            return None

    async def scrape_multiple(self, urls: List[str], max_concurrent: int = 5) -> List[ScrapedContent]:
        """
        Scrape multiple URLs concurrently.

        Args:
            urls: List of URLs to scrape
            max_concurrent: Maximum concurrent requests

        Returns:
            List of successfully scraped content
        """
        import asyncio

        results = []
        semaphore = asyncio.Semaphore(max_concurrent)

        async def scrape_with_semaphore(url: str):
            async with semaphore:
                return await self.scrape(url)

        tasks = [scrape_with_semaphore(url) for url in urls]
        scraped = await asyncio.gather(*tasks, return_exceptions=True)

        for content in scraped:
            if isinstance(content, ScrapedContent):
                results.append(content)

        return results


async def create_content_scraper(timeout: float = 30.0) -> ContentScraper:
    """
    Factory function to create ContentScraper instance.

    Args:
        timeout: Request timeout

    Returns:
        ContentScraper instance
    """
    return ContentScraper(timeout=timeout)
