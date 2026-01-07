"""
Unit tests for Content Scraper module.

Tests web scraping functionality including:
- HTML content extraction
- Code snippet extraction
- Language detection
- Content type detection
- StackOverflow answer extraction
"""

import pytest
from bs4 import BeautifulSoup

from app.research.scraper import (
    ContentScraper,
    ScrapedContent,
    CodeSnippet,
    ContentType,
)


@pytest.fixture
async def scraper():
    """Create ContentScraper instance."""
    s = ContentScraper()
    yield s
    await s.close()


class TestCodeSnippet:
    """Test CodeSnippet class."""

    def test_to_dict(self):
        """Test conversion to dictionary."""
        snippet = CodeSnippet(
            code="print('hello')",
            language="python",
            description="Print hello",
            source_url="https://example.com",
        )

        data = snippet.to_dict()

        assert data["code"] == "print('hello')"
        assert data["language"] == "python"
        assert data["description"] == "Print hello"
        assert data["source_url"] == "https://example.com"


class TestScrapedContent:
    """Test ScrapedContent class."""

    def test_to_dict(self):
        """Test conversion to dictionary."""
        content = ScrapedContent(
            url="https://example.com",
            title="Test Page",
            text_content="Some text content",
            code_snippets=[
                CodeSnippet(code="test", language="python")
            ],
            content_type=ContentType.DOCUMENTATION,
        )

        data = content.to_dict()

        assert data["url"] == "https://example.com"
        assert data["title"] == "Test Page"
        assert "text_content" in data
        assert len(data["code_snippets"]) == 1
        assert data["content_type"] == "documentation"

    def test_text_truncation(self):
        """Test text content is truncated in dict."""
        long_text = "x" * 1000
        content = ScrapedContent(
            url="https://example.com",
            title="Test",
            text_content=long_text,
        )

        data = content.to_dict()
        assert len(data["text_content"]) <= 503  # 500 + "..."


class TestContentScraper:
    """Test ContentScraper class."""

    def test_initialization(self):
        """Test scraper initialization."""
        scraper = ContentScraper(timeout=60.0)
        assert scraper.timeout == 60.0

    def test_detect_content_type_documentation(self, scraper):
        """Test documentation site detection."""
        url = "https://docs.python.org/3/tutorial/"
        soup = BeautifulSoup("<html></html>", "html.parser")

        content_type = scraper._detect_content_type(url, soup)
        assert content_type == ContentType.DOCUMENTATION

    def test_detect_content_type_discussion(self, scraper):
        """Test discussion site detection."""
        url = "https://stackoverflow.com/questions/123/python-error"
        soup = BeautifulSoup("<html></html>", "html.parser")

        content_type = scraper._detect_content_type(url, soup)
        assert content_type == ContentType.DISCUSSION

    def test_detect_content_type_tutorial(self, scraper):
        """Test tutorial detection."""
        url = "https://example.com/python-tutorial"
        soup = BeautifulSoup("<html></html>", "html.parser")

        content_type = scraper._detect_content_type(url, soup)
        assert content_type == ContentType.TUTORIAL

    def test_detect_language_from_class(self, scraper):
        """Test language detection from HTML class."""
        html = '<code class="language-python">def test(): pass</code>'
        soup = BeautifulSoup(html, "html.parser")
        code_elem = soup.find("code")

        language = scraper._detect_language(code_elem, "def test(): pass")
        assert language == "python"

    def test_detect_language_from_content_python(self, scraper):
        """Test Python language detection from code content."""
        html = '<code>def test():\n    pass</code>'
        soup = BeautifulSoup(html, "html.parser")
        code_elem = soup.find("code")
        code_text = code_elem.get_text()

        language = scraper._detect_language(code_elem, code_text)
        assert language == "python"

    def test_detect_language_from_content_javascript(self, scraper):
        """Test JavaScript language detection from code content."""
        html = '<code>const x = function() { return 1; }</code>'
        soup = BeautifulSoup(html, "html.parser")
        code_elem = soup.find("code")
        code_text = code_elem.get_text()

        language = scraper._detect_language(code_elem, code_text)
        assert language == "javascript"

    def test_extract_code_snippets(self, scraper):
        """Test code snippet extraction."""
        html = """
        <html>
            <body>
                <h2>Example Code</h2>
                <pre><code class="language-python">
def hello():
    print("Hello, World!")
                </code></pre>
                <h2>Another Example</h2>
                <pre><code class="language-javascript">
function hello() {
    console.log("Hello!");
}
                </code></pre>
            </body>
        </html>
        """
        soup = BeautifulSoup(html, "html.parser")

        snippets = scraper._extract_code_snippets(soup, "https://example.com")

        assert len(snippets) >= 1
        assert any("hello" in s.code.lower() for s in snippets)
        assert any(s.language == "python" for s in snippets)

    def test_extract_code_snippets_with_description(self, scraper):
        """Test code snippet extraction with descriptions."""
        html = """
        <html>
            <body>
                <h3>Print Hello World</h3>
                <pre><code>print("Hello, World!")</code></pre>
            </body>
        </html>
        """
        soup = BeautifulSoup(html, "html.parser")

        snippets = scraper._extract_code_snippets(soup, "https://example.com")

        assert len(snippets) >= 1
        # Description should be extracted from preceding heading
        assert snippets[0].description is not None
        assert "Hello World" in snippets[0].description

    def test_clean_text(self, scraper):
        """Test text cleaning."""
        html = """
        <html>
            <head><title>Test</title></head>
            <body>
                <nav>Navigation</nav>
                <main>
                    <p>This is   some    text.</p>
                    <p>Another paragraph.</p>
                </main>
                <script>console.log('remove this');</script>
                <footer>Footer content</footer>
            </body>
        </html>
        """
        soup = BeautifulSoup(html, "html.parser")

        text = scraper._clean_text(soup)

        # Should include main content
        assert "This is some text" in text
        assert "Another paragraph" in text

        # Should remove scripts
        assert "console.log" not in text

        # Should remove excessive whitespace
        assert "   " not in text

    def test_extract_metadata(self, scraper):
        """Test metadata extraction."""
        html = """
        <html>
            <head>
                <title>Test Page</title>
                <meta name="description" content="Test description">
                <meta name="keywords" content="test, python, coding">
                <meta name="author" content="Test Author">
                <meta property="og:title" content="OG Title">
            </head>
            <body>Content</body>
        </html>
        """
        soup = BeautifulSoup(html, "html.parser")

        metadata = scraper._extract_metadata(soup)

        assert metadata["description"] == "Test description"
        assert metadata["keywords"] == "test, python, coding"
        assert metadata["author"] == "Test Author"
        assert metadata["og_title"] == "OG Title"

    def test_extract_stackoverflow_answer(self, scraper):
        """Test StackOverflow answer extraction."""
        html = """
        <html>
            <body>
                <div class="answer accepted-answer">
                    <div class="js-vote-count">42</div>
                    <div class="s-prose">
                        <p>This is the accepted answer with detailed explanation.</p>
                    </div>
                </div>
                <div class="answer">
                    <div class="js-vote-count">10</div>
                    <div class="s-prose">
                        <p>This is another answer.</p>
                    </div>
                </div>
            </body>
        </html>
        """
        soup = BeautifulSoup(html, "html.parser")

        answer = scraper._extract_stackoverflow_answer(soup)

        assert answer is not None
        assert "accepted answer" in answer.lower()
        assert "detailed explanation" in answer.lower()

    def test_extract_stackoverflow_highest_voted(self, scraper):
        """Test StackOverflow highest voted answer extraction."""
        html = """
        <html>
            <body>
                <div class="answer">
                    <div class="js-vote-count">100</div>
                    <div class="s-prose">
                        <p>This is the highest voted answer.</p>
                    </div>
                </div>
                <div class="answer">
                    <div class="js-vote-count">10</div>
                    <div class="s-prose">
                        <p>This is a lower voted answer.</p>
                    </div>
                </div>
            </body>
        </html>
        """
        soup = BeautifulSoup(html, "html.parser")

        answer = scraper._extract_stackoverflow_answer(soup)

        assert answer is not None
        assert "highest voted" in answer.lower()

    def test_find_code_description(self, scraper):
        """Test finding code description from nearby elements."""
        html = """
        <html>
            <body>
                <h3>How to print in Python</h3>
                <pre><code>print("Hello")</code></pre>
            </body>
        </html>
        """
        soup = BeautifulSoup(html, "html.parser")
        code_elem = soup.find("code")

        description = scraper._find_code_description(code_elem)

        assert description is not None
        assert "print in Python" in description


@pytest.mark.integration
class TestContentScraperIntegration:
    """Integration tests requiring network access."""

    @pytest.mark.asyncio
    async def test_scrape_real_page(self):
        """Test scraping a real page (requires network)."""
        scraper = ContentScraper()

        try:
            # Use a reliable, simple page
            url = "https://example.com"
            content = await scraper.scrape(url)

            assert content is not None
            assert content.url == url
            assert content.title
            assert content.text_content
            assert isinstance(content.content_type, ContentType)

        finally:
            await scraper.close()

    @pytest.mark.asyncio
    async def test_scrape_multiple_urls(self):
        """Test scraping multiple URLs concurrently."""
        scraper = ContentScraper()

        urls = [
            "https://example.com",
            "https://example.org",
        ]

        try:
            contents = await scraper.scrape_multiple(urls, max_concurrent=2)

            assert len(contents) > 0
            assert all(isinstance(c, ScrapedContent) for c in contents)

        finally:
            await scraper.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
