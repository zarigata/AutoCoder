"""
Research Agent - Performs web research when LLMs lack knowledge.
Searches, scrapes, caches, and synthesizes information.
"""

import hashlib
import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx
from bs4 import BeautifulSoup

from app.agents.base import (
    AgentCapability,
    AgentContext,
    AgentResult,
    AgentType,
    BaseAgent,
)
from app.llm.base import LLMProvider, TaskComplexity
from app.storage.models import TaskType


class ResearchAgent(BaseAgent):
    """
    Agent responsible for web research and knowledge gathering.

    Specializes in:
    - Searching web for solutions
    - Scraping and parsing content
    - Caching research results
    - Synthesizing findings with LLM
    - Learning from errors
    """

    def __init__(self, cache_dir: Optional[str] = None):
        """
        Initialize research agent.

        Args:
            cache_dir: Directory to cache research results
        """
        super().__init__(
            agent_type=AgentType.RESEARCH,
            capabilities=[
                AgentCapability.WEB_SEARCH,
                AgentCapability.CODE_ANALYSIS,
                AgentCapability.DOCUMENTATION,
            ],
            preferred_llm=LLMProvider.GEMINI,  # Use Gemini for research (good balance)
            default_complexity=TaskComplexity.MEDIUM,
        )

        self.cache_dir = cache_dir or "data/cache/research"
        os.makedirs(self.cache_dir, exist_ok=True)

    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute research task.

        Args:
            context: Contains research query and context

        Returns:
            AgentResult with research findings
        """
        await self.validate_context(context)

        task = context.task
        query = context.task_data.get("query", task.description)
        error_context = context.task_data.get("error_context", "")
        search_depth = context.task_data.get("search_depth", 5)  # Number of results to examine

        try:
            # Check cache first
            cached_result = await self._check_cache(query)
            if cached_result:
                return self.create_result(
                    success=True,
                    output=cached_result["summary"],
                    artifacts={
                        "research_data": cached_result,
                        "from_cache": True,
                    },
                    metadata={"cache_hit": True},
                )

            # Perform fresh research
            result = await self._research(
                query=query,
                error_context=error_context,
                search_depth=search_depth,
            )

            # Cache the result
            await self._cache_result(query, result)

            return result

        except Exception as e:
            return self.create_result(
                success=False,
                output="",
                error_message=f"Research failed: {str(e)}",
            )

    async def _research(
        self, query: str, error_context: str, search_depth: int
    ) -> AgentResult:
        """
        Perform web research.

        Args:
            query: Research query
            error_context: Additional error context
            search_depth: Number of results to examine

        Returns:
            AgentResult with findings
        """
        # Step 1: Search web
        search_results = await self._search_web(query, limit=search_depth)

        if not search_results:
            return self.create_result(
                success=False,
                output="No search results found",
                error_message="Web search returned no results",
            )

        # Step 2: Scrape and extract content from top results
        content_pieces = await self._scrape_results(search_results)

        # Step 3: Synthesize findings using LLM
        synthesis = await self._synthesize_findings(
            query=query,
            error_context=error_context,
            content_pieces=content_pieces,
            sources=search_results,
        )

        return self.create_result(
            success=True,
            output=synthesis["summary"],
            artifacts={
                "research_data": {
                    "query": query,
                    "sources": search_results,
                    "content": content_pieces,
                    "synthesis": synthesis,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            },
            metadata={
                "sources_examined": len(search_results),
                "content_pieces": len(content_pieces),
            },
        )

    async def _search_web(self, query: str, limit: int = 5) -> List[Dict[str, str]]:
        """
        Search web for query.

        Args:
            query: Search query
            limit: Maximum results to return

        Returns:
            List of search results with title, url, snippet
        """
        # Note: In production, you'd use a real search API (Google Custom Search, DuckDuckGo, etc.)
        # For now, using DuckDuckGo HTML scraping as example

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # DuckDuckGo HTML search
                response = await client.get(
                    "https://html.duckduckgo.com/html/",
                    params={"q": query},
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                    },
                )

                if response.status_code != 200:
                    return []

                soup = BeautifulSoup(response.text, "html.parser")
                results = []

                # Parse results
                for result_div in soup.find_all("div", class_="result")[:limit]:
                    title_tag = result_div.find("a", class_="result__a")
                    snippet_tag = result_div.find("a", class_="result__snippet")

                    if title_tag:
                        results.append({
                            "title": title_tag.get_text(strip=True),
                            "url": title_tag.get("href", ""),
                            "snippet": snippet_tag.get_text(strip=True) if snippet_tag else "",
                        })

                return results

        except Exception as e:
            print(f"Search failed: {e}")
            return []

    async def _scrape_results(
        self, search_results: List[Dict[str, str]]
    ) -> List[Dict[str, str]]:
        """
        Scrape content from search result URLs.

        Args:
            search_results: List of search results

        Returns:
            List of content pieces with url and text
        """
        content_pieces = []

        async with httpx.AsyncClient(timeout=30.0) as client:
            for result in search_results:
                try:
                    url = result["url"]

                    # Skip PDFs and other binary formats
                    if url.endswith((".pdf", ".zip", ".tar.gz")):
                        continue

                    response = await client.get(
                        url,
                        headers={
                            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                        },
                        follow_redirects=True,
                    )

                    if response.status_code != 200:
                        continue

                    # Parse HTML
                    soup = BeautifulSoup(response.text, "html.parser")

                    # Remove script and style tags
                    for tag in soup(["script", "style", "nav", "footer", "header"]):
                        tag.decompose()

                    # Extract main content
                    # Try to find main content area
                    main_content = (
                        soup.find("main")
                        or soup.find("article")
                        or soup.find("div", class_="content")
                        or soup.body
                    )

                    if main_content:
                        text = main_content.get_text(separator="\n", strip=True)

                        # Limit content length
                        max_chars = 5000
                        if len(text) > max_chars:
                            text = text[:max_chars] + "..."

                        content_pieces.append({
                            "url": url,
                            "title": result["title"],
                            "text": text,
                        })

                except Exception as e:
                    # Skip failed scrapes
                    print(f"Failed to scrape {result.get('url')}: {e}")
                    continue

        return content_pieces

    async def _synthesize_findings(
        self,
        query: str,
        error_context: str,
        content_pieces: List[Dict[str, str]],
        sources: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """
        Synthesize research findings using LLM.

        Args:
            query: Original query
            error_context: Error context
            content_pieces: Scraped content
            sources: Search result sources

        Returns:
            Synthesis dictionary with summary and key points
        """
        system_prompt = """You are a research analyst synthesizing web research findings.

Your role:
1. Analyze multiple sources
2. Extract key information relevant to the query
3. Synthesize a clear, actionable summary
4. Provide code examples if applicable
5. Cite sources

Be concise but thorough. Focus on practical, actionable information."""

        # Build synthesis prompt
        user_prompt = f"""Synthesize research findings for this query:

QUERY:
{query}

"""

        if error_context:
            user_prompt += f"""ERROR CONTEXT:
{error_context}

"""

        user_prompt += f"""SOURCES ({len(sources)} examined):
"""
        for i, source in enumerate(sources, 1):
            user_prompt += f"{i}. {source['title']} - {source['url']}\n"

        user_prompt += f"""\nCONTENT EXCERPTS:
"""
        for i, piece in enumerate(content_pieces, 1):
            user_prompt += f"\n--- Source {i}: {piece['title']} ---\n"
            user_prompt += piece["text"][:1500] + "\n"  # Limit per source

        user_prompt += """\n\nProvide:
1. Clear summary of the solution/answer
2. Key points (3-5 bullets)
3. Code examples if applicable
4. Recommended approach
5. Source citations

Format as markdown."""

        # Generate synthesis
        response = await self.generate_with_llm(
            prompt=user_prompt,
            system_prompt=system_prompt,
            complexity=TaskComplexity.MEDIUM,
            task_type="research",
            max_tokens=4096,
            temperature=0.5,
        )

        return {
            "summary": response.content,
            "sources_cited": [s["url"] for s in sources],
            "content_analyzed": len(content_pieces),
        }

    async def _check_cache(self, query: str) -> Optional[Dict[str, Any]]:
        """
        Check if query result is cached.

        Args:
            query: Research query

        Returns:
            Cached result or None
        """
        cache_key = self._get_cache_key(query)
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")

        if os.path.exists(cache_file):
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    cached = json.load(f)

                # Check if cache is still fresh (7 days)
                cached_time = datetime.fromisoformat(cached["timestamp"])
                age_days = (datetime.utcnow() - cached_time).days

                if age_days < 7:
                    return cached["data"]

            except Exception:
                pass

        return None

    async def _cache_result(self, query: str, result: AgentResult):
        """
        Cache research result.

        Args:
            query: Research query
            result: Research result to cache
        """
        if not result.success:
            return

        cache_key = self._get_cache_key(query)
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")

        cache_data = {
            "query": query,
            "timestamp": datetime.utcnow().isoformat(),
            "data": result.artifacts.get("research_data", {}),
        }

        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(cache_data, f, indent=2)
        except Exception as e:
            print(f"Failed to cache research result: {e}")

    def _get_cache_key(self, query: str) -> str:
        """Generate cache key from query."""
        # Use hash of normalized query
        normalized = query.lower().strip()
        return hashlib.md5(normalized.encode()).hexdigest()
