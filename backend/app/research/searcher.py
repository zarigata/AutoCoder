"""
Web Searcher - Multi-engine web search for AutoCoder research.

This module provides web search capabilities for finding solutions, documentation,
and code examples when the system encounters knowledge gaps.

Supports:
- DuckDuckGo (default, no API key required)
- Google (optional, requires API key)
- Bing (optional, requires API key)
- Rate limiting and caching
- Query formulation from error messages
- Result ranking and filtering

Author: AutoCoder Development Team
Version: 1.0.0
"""

import asyncio
import hashlib
import json
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup


class SearchEngine(str, Enum):
    """Supported search engines."""
    DUCKDUCKGO = "duckduckgo"
    GOOGLE = "google"
    BING = "bing"


class ResultRelevance(str, Enum):
    """Search result relevance levels."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class SearchResult:
    """Search result data."""
    title: str
    url: str
    snippet: str
    relevance: ResultRelevance = ResultRelevance.MEDIUM
    source: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "title": self.title,
            "url": self.url,
            "snippet": self.snippet,
            "relevance": self.relevance.value,
            "source": self.source,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class SearchQuery:
    """Search query with metadata."""
    query: str
    context: Optional[str] = None
    language: str = "en"
    max_results: int = 10
    safe_search: bool = True

    def to_cache_key(self) -> str:
        """Generate cache key from query."""
        key_data = f"{self.query}:{self.language}:{self.max_results}"
        return hashlib.md5(key_data.encode()).hexdigest()


class WebSearcher:
    """
    Multi-engine web searcher with rate limiting and caching.

    Provides intelligent web search for finding solutions, documentation,
    and code examples during autonomous execution.
    """

    # Rate limits (requests per minute)
    RATE_LIMITS = {
        SearchEngine.DUCKDUCKGO: 30,  # Conservative limit
        SearchEngine.GOOGLE: 100,
        SearchEngine.BING: 100,
    }

    # Cache TTL (time to live)
    CACHE_TTL_HOURS = 24

    def __init__(
        self,
        cache_dir: Optional[Path] = None,
        google_api_key: Optional[str] = None,
        google_cx: Optional[str] = None,
        bing_api_key: Optional[str] = None,
        default_engine: SearchEngine = SearchEngine.DUCKDUCKGO,
    ):
        """
        Initialize web searcher.

        Args:
            cache_dir: Directory for caching results
            google_api_key: Google Custom Search API key
            google_cx: Google Custom Search Engine ID
            bing_api_key: Bing Search API key
            default_engine: Default search engine to use
        """
        self.cache_dir = cache_dir or Path.home() / ".autocoder" / "search_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.google_api_key = google_api_key
        self.google_cx = google_cx
        self.bing_api_key = bing_api_key
        self.default_engine = default_engine

        # Rate limiting trackers
        self._request_times: Dict[SearchEngine, List[float]] = {
            engine: [] for engine in SearchEngine
        }

        # HTTP client
        self._client = httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={
                "User-Agent": "AutoCoder/1.0 (Research Bot; +https://github.com/autocoder)"
            }
        )

    async def close(self):
        """Close HTTP client."""
        await self._client.aclose()

    def _check_rate_limit(self, engine: SearchEngine) -> bool:
        """
        Check if we're within rate limits.

        Args:
            engine: Search engine to check

        Returns:
            True if we can make a request
        """
        now = time.time()
        limit = self.RATE_LIMITS[engine]

        # Remove old timestamps (older than 1 minute)
        self._request_times[engine] = [
            t for t in self._request_times[engine]
            if now - t < 60
        ]

        return len(self._request_times[engine]) < limit

    def _record_request(self, engine: SearchEngine):
        """Record a request for rate limiting."""
        self._request_times[engine].append(time.time())

    async def _wait_for_rate_limit(self, engine: SearchEngine, max_wait: float = 60.0):
        """
        Wait until we're within rate limits.

        Args:
            engine: Search engine
            max_wait: Maximum wait time in seconds
        """
        start = time.time()

        while not self._check_rate_limit(engine):
            if time.time() - start > max_wait:
                raise TimeoutError(f"Rate limit wait exceeded {max_wait}s for {engine.value}")

            await asyncio.sleep(1)

    def _get_cache_path(self, query: SearchQuery) -> Path:
        """Get cache file path for query."""
        cache_key = query.to_cache_key()
        return self.cache_dir / f"{cache_key}.json"

    def _load_from_cache(self, query: SearchQuery) -> Optional[List[SearchResult]]:
        """Load results from cache if available and fresh."""
        cache_path = self._get_cache_path(query)

        if not cache_path.exists():
            return None

        try:
            data = json.loads(cache_path.read_text())

            # Check if cache is still fresh
            cached_time = datetime.fromisoformat(data["timestamp"])
            if datetime.now() - cached_time > timedelta(hours=self.CACHE_TTL_HOURS):
                return None

            # Reconstruct results
            results = []
            for result_data in data["results"]:
                results.append(SearchResult(
                    title=result_data["title"],
                    url=result_data["url"],
                    snippet=result_data["snippet"],
                    relevance=ResultRelevance(result_data.get("relevance", "medium")),
                    source=result_data.get("source"),
                    timestamp=datetime.fromisoformat(result_data["timestamp"]),
                ))

            return results

        except Exception as e:
            print(f"⚠️  Cache read error: {e}")
            return None

    def _save_to_cache(self, query: SearchQuery, results: List[SearchResult]):
        """Save results to cache."""
        cache_path = self._get_cache_path(query)

        try:
            data = {
                "query": query.query,
                "timestamp": datetime.now().isoformat(),
                "results": [r.to_dict() for r in results],
            }

            cache_path.write_text(json.dumps(data, indent=2))

        except Exception as e:
            print(f"⚠️  Cache write error: {e}")

    async def search_duckduckgo(self, query: SearchQuery) -> List[SearchResult]:
        """
        Search using DuckDuckGo HTML.

        Args:
            query: Search query

        Returns:
            List of search results
        """
        await self._wait_for_rate_limit(SearchEngine.DUCKDUCKGO)

        url = f"https://html.duckduckgo.com/html/"
        params = {
            "q": query.query,
            "kl": query.language,
        }

        try:
            self._record_request(SearchEngine.DUCKDUCKGO)
            response = await self._client.post(url, data=params)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")
            results = []

            # Parse results
            for result_div in soup.find_all("div", class_="result"):
                title_tag = result_div.find("a", class_="result__a")
                snippet_tag = result_div.find("a", class_="result__snippet")

                if title_tag and snippet_tag:
                    title = title_tag.get_text(strip=True)
                    url = title_tag.get("href", "")
                    snippet = snippet_tag.get_text(strip=True)

                    # Clean URL (DuckDuckGo uses redirect)
                    if url.startswith("//duckduckgo.com/l/"):
                        # Extract actual URL from redirect
                        match = re.search(r"uddg=([^&]+)", url)
                        if match:
                            from urllib.parse import unquote
                            url = unquote(match.group(1))

                    results.append(SearchResult(
                        title=title,
                        url=url,
                        snippet=snippet,
                        source="duckduckgo",
                    ))

                if len(results) >= query.max_results:
                    break

            return results

        except Exception as e:
            print(f"⚠️  DuckDuckGo search error: {e}")
            return []

    async def search_google(self, query: SearchQuery) -> List[SearchResult]:
        """
        Search using Google Custom Search API.

        Args:
            query: Search query

        Returns:
            List of search results
        """
        if not self.google_api_key or not self.google_cx:
            raise ValueError("Google API key and CX required for Google search")

        await self._wait_for_rate_limit(SearchEngine.GOOGLE)

        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            "key": self.google_api_key,
            "cx": self.google_cx,
            "q": query.query,
            "num": min(query.max_results, 10),
            "safe": "active" if query.safe_search else "off",
        }

        try:
            self._record_request(SearchEngine.GOOGLE)
            response = await self._client.get(url, params=params)
            response.raise_for_status()

            data = response.json()
            results = []

            for item in data.get("items", []):
                results.append(SearchResult(
                    title=item.get("title", ""),
                    url=item.get("link", ""),
                    snippet=item.get("snippet", ""),
                    source="google",
                ))

            return results

        except Exception as e:
            print(f"⚠️  Google search error: {e}")
            return []

    async def search(
        self,
        query: SearchQuery,
        engine: Optional[SearchEngine] = None,
        use_cache: bool = True,
    ) -> List[SearchResult]:
        """
        Perform web search with specified engine.

        Args:
            query: Search query
            engine: Search engine to use (None = default)
            use_cache: Use cached results if available

        Returns:
            List of search results
        """
        # Check cache first
        if use_cache:
            cached = self._load_from_cache(query)
            if cached:
                return cached

        # Use specified engine or default
        engine = engine or self.default_engine

        # Perform search
        if engine == SearchEngine.DUCKDUCKGO:
            results = await self.search_duckduckgo(query)
        elif engine == SearchEngine.GOOGLE:
            results = await self.search_google(query)
        else:
            raise ValueError(f"Unsupported search engine: {engine}")

        # Rank results
        results = self._rank_results(results, query)

        # Cache results
        if use_cache and results:
            self._save_to_cache(query, results)

        return results

    def _rank_results(
        self,
        results: List[SearchResult],
        query: SearchQuery
    ) -> List[SearchResult]:
        """
        Rank and filter search results by relevance.

        Args:
            results: Search results to rank
            query: Original query

        Returns:
            Ranked results
        """
        # Keywords from query
        keywords = set(query.query.lower().split())

        # Preferred domains for code/documentation
        preferred_domains = [
            "stackoverflow.com",
            "github.com",
            "docs.python.org",
            "developer.mozilla.org",
            "npmjs.com",
            "pypi.org",
        ]

        for result in results:
            score = 0

            # Check title relevance
            title_lower = result.title.lower()
            matching_keywords = sum(1 for kw in keywords if kw in title_lower)
            score += matching_keywords * 2

            # Check snippet relevance
            snippet_lower = result.snippet.lower()
            matching_keywords = sum(1 for kw in keywords if kw in snippet_lower)
            score += matching_keywords

            # Boost preferred domains
            if any(domain in result.url for domain in preferred_domains):
                score += 3

            # Assign relevance
            if score >= 5:
                result.relevance = ResultRelevance.HIGH
            elif score >= 2:
                result.relevance = ResultRelevance.MEDIUM
            else:
                result.relevance = ResultRelevance.LOW

        # Sort by relevance
        results.sort(
            key=lambda r: (
                r.relevance == ResultRelevance.HIGH,
                r.relevance == ResultRelevance.MEDIUM,
                r.relevance == ResultRelevance.LOW,
            ),
            reverse=True
        )

        return results

    def formulate_query_from_error(self, error_message: str, context: Optional[str] = None) -> str:
        """
        Formulate search query from error message.

        Args:
            error_message: Error message text
            context: Optional context (language, framework, etc.)

        Returns:
            Search query string
        """
        # Extract key parts of error
        query_parts = []

        # Add context if provided
        if context:
            query_parts.append(context)

        # Extract error type
        error_type_match = re.search(r'(\w+Error|\w+Exception)', error_message)
        if error_type_match:
            query_parts.append(error_type_match.group(1))

        # Extract key message (first line usually most relevant)
        first_line = error_message.split('\n')[0].strip()
        # Remove file paths and line numbers
        cleaned = re.sub(r'File ".*?", line \d+', '', first_line)
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()

        if cleaned:
            query_parts.append(cleaned)

        query = " ".join(query_parts)

        # Limit length
        if len(query) > 200:
            query = query[:197] + "..."

        return query


async def create_web_searcher(
    cache_dir: Optional[Path] = None,
    google_api_key: Optional[str] = None,
    google_cx: Optional[str] = None,
    bing_api_key: Optional[str] = None,
) -> WebSearcher:
    """
    Factory function to create WebSearcher instance.

    Args:
        cache_dir: Cache directory
        google_api_key: Google API key
        google_cx: Google CX
        bing_api_key: Bing API key

    Returns:
        WebSearcher instance
    """
    return WebSearcher(
        cache_dir=cache_dir,
        google_api_key=google_api_key,
        google_cx=google_cx,
        bing_api_key=bing_api_key,
    )
