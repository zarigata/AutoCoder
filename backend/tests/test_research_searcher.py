"""
Unit tests for Web Searcher module.

Tests web search functionality including:
- DuckDuckGo search
- Query formulation from errors
- Result ranking
- Caching
- Rate limiting
"""

import pytest
import asyncio
from pathlib import Path
from datetime import datetime, timedelta
import json
import tempfile

from app.research.searcher import (
    WebSearcher,
    SearchQuery,
    SearchResult,
    SearchEngine,
    ResultRelevance,
)


@pytest.fixture
def temp_cache_dir():
    """Create temporary cache directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
async def searcher(temp_cache_dir):
    """Create WebSearcher instance."""
    s = WebSearcher(cache_dir=temp_cache_dir)
    yield s
    await s.close()


class TestSearchQuery:
    """Test SearchQuery class."""

    def test_cache_key_generation(self):
        """Test cache key is generated consistently."""
        query1 = SearchQuery(query="python error", max_results=10)
        query2 = SearchQuery(query="python error", max_results=10)
        query3 = SearchQuery(query="python error", max_results=5)

        assert query1.to_cache_key() == query2.to_cache_key()
        assert query1.to_cache_key() != query3.to_cache_key()

    def test_cache_key_uniqueness(self):
        """Test different queries produce different cache keys."""
        query1 = SearchQuery(query="python error")
        query2 = SearchQuery(query="javascript error")

        assert query1.to_cache_key() != query2.to_cache_key()


class TestSearchResult:
    """Test SearchResult class."""

    def test_to_dict(self):
        """Test conversion to dictionary."""
        result = SearchResult(
            title="Test Title",
            url="https://example.com",
            snippet="Test snippet",
            relevance=ResultRelevance.HIGH,
            source="test",
        )

        data = result.to_dict()

        assert data["title"] == "Test Title"
        assert data["url"] == "https://example.com"
        assert data["snippet"] == "Test snippet"
        assert data["relevance"] == "high"
        assert data["source"] == "test"
        assert "timestamp" in data


class TestWebSearcher:
    """Test WebSearcher class."""

    def test_initialization(self, temp_cache_dir):
        """Test searcher initialization."""
        searcher = WebSearcher(cache_dir=temp_cache_dir)

        assert searcher.cache_dir == temp_cache_dir
        assert searcher.default_engine == SearchEngine.DUCKDUCKGO
        assert temp_cache_dir.exists()

    def test_rate_limiting(self, searcher):
        """Test rate limiting logic."""
        engine = SearchEngine.DUCKDUCKGO

        # Should allow initially
        assert searcher._check_rate_limit(engine)

        # Record requests up to limit
        limit = searcher.RATE_LIMITS[engine]
        for _ in range(limit):
            searcher._record_request(engine)

        # Should now deny
        assert not searcher._check_rate_limit(engine)

    def test_query_formulation_from_error(self, searcher):
        """Test formulating search query from error message."""
        error = """
        Traceback (most recent call last):
          File "test.py", line 10, in <module>
            result = divide(10, 0)
        ZeroDivisionError: division by zero
        """

        query = searcher.formulate_query_from_error(error, context="python")

        assert "python" in query.lower()
        assert "zerodivisionerror" in query.lower()

    def test_query_formulation_with_context(self, searcher):
        """Test query formulation with context."""
        error = "TypeError: cannot concatenate str and int"
        query = searcher.formulate_query_from_error(error, context="python")

        assert "python" in query.lower()
        assert "typeerror" in query.lower()

    def test_result_ranking(self, searcher):
        """Test result ranking by relevance."""
        query = SearchQuery(query="python error handling")

        results = [
            SearchResult(
                title="Python Error Handling Tutorial",
                url="https://stackoverflow.com/questions/123",
                snippet="How to handle errors in Python with try except",
            ),
            SearchResult(
                title="Unrelated Article",
                url="https://example.com/article",
                snippet="This is about something else entirely",
            ),
            SearchResult(
                title="Python Exceptions Documentation",
                url="https://docs.python.org/exceptions",
                snippet="Official Python documentation for exception handling",
            ),
        ]

        ranked = searcher._rank_results(results, query)

        # First result should be high relevance (StackOverflow + keywords)
        assert ranked[0].relevance == ResultRelevance.HIGH

        # Last should be lower relevance
        assert ranked[-1].relevance == ResultRelevance.LOW

    def test_cache_save_and_load(self, searcher, temp_cache_dir):
        """Test caching functionality."""
        query = SearchQuery(query="test query")
        results = [
            SearchResult(
                title="Test",
                url="https://example.com",
                snippet="Test snippet",
            )
        ]

        # Save to cache
        searcher._save_to_cache(query, results)

        # Load from cache
        cached = searcher._load_from_cache(query)

        assert cached is not None
        assert len(cached) == 1
        assert cached[0].title == "Test"
        assert cached[0].url == "https://example.com"

    def test_cache_expiration(self, searcher, temp_cache_dir):
        """Test cache expiration."""
        query = SearchQuery(query="test query")
        results = [
            SearchResult(
                title="Test",
                url="https://example.com",
                snippet="Test snippet",
            )
        ]

        # Save to cache
        searcher._save_to_cache(query, results)

        # Modify cache file to have old timestamp
        cache_path = searcher._get_cache_path(query)
        data = json.loads(cache_path.read_text())
        old_time = datetime.now() - timedelta(hours=25)
        data["timestamp"] = old_time.isoformat()
        cache_path.write_text(json.dumps(data))

        # Should return None (expired)
        cached = searcher._load_from_cache(query)
        assert cached is None

    @pytest.mark.asyncio
    async def test_search_with_cache(self, searcher):
        """Test search uses cache."""
        query = SearchQuery(query="python test", max_results=5)

        # Pre-populate cache
        results = [
            SearchResult(
                title="Cached Result",
                url="https://example.com",
                snippet="From cache",
            )
        ]
        searcher._save_to_cache(query, results)

        # Search should return cached results
        search_results = await searcher.search(query, use_cache=True)

        assert len(search_results) == 1
        assert search_results[0].title == "Cached Result"

    @pytest.mark.asyncio
    async def test_rate_limit_wait(self, searcher):
        """Test rate limit waiting."""
        engine = SearchEngine.DUCKDUCKGO

        # Fill up rate limit
        limit = searcher.RATE_LIMITS[engine]
        for _ in range(limit):
            searcher._record_request(engine)

        # Should timeout
        with pytest.raises(TimeoutError):
            await searcher._wait_for_rate_limit(engine, max_wait=0.1)


@pytest.mark.integration
class TestWebSearcherIntegration:
    """Integration tests requiring network access."""

    @pytest.mark.asyncio
    async def test_duckduckgo_search_live(self, temp_cache_dir):
        """Test actual DuckDuckGo search (requires network)."""
        searcher = WebSearcher(cache_dir=temp_cache_dir)
        query = SearchQuery(query="python programming", max_results=5)

        try:
            results = await searcher.search_duckduckgo(query)

            assert len(results) > 0
            assert all(isinstance(r, SearchResult) for r in results)
            assert all(r.url for r in results)
            assert all(r.title for r in results)

        finally:
            await searcher.close()

    @pytest.mark.asyncio
    async def test_search_error_handling(self, temp_cache_dir):
        """Test search handles errors gracefully."""
        searcher = WebSearcher(cache_dir=temp_cache_dir)
        query = SearchQuery(query="test", max_results=5)

        # Should not raise, even with network issues
        try:
            results = await searcher.search(query)
            # Results may be empty on failure, but shouldn't crash
            assert isinstance(results, list)
        finally:
            await searcher.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
