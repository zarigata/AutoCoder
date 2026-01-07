"""
Research API endpoints - RESTful API for web research and learning.

Provides endpoints for:
- Web search
- Content scraping
- Solution caching
- Learning synthesis
- Research history

Author: AutoCoder Development Team
Version: 1.0.0
"""

from typing import List, Optional, Dict, Any
from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.research.searcher import (
    WebSearcher,
    SearchQuery,
    SearchEngine,
    create_web_searcher,
)
from app.research.scraper import (
    ContentScraper,
    create_content_scraper,
)
from app.research.cache import (
    SolutionCache,
    CacheEntryType,
    create_solution_cache,
)
from app.research.learning import (
    LearningSynthesizer,
    create_learning_synthesizer,
)


router = APIRouter(prefix="/research", tags=["research"])


# ================== Request/Response Schemas ==================

class SearchRequest(BaseModel):
    """Web search request."""
    query: str = Field(..., description="Search query")
    max_results: int = Field(10, ge=1, le=50, description="Maximum results")
    engine: Optional[SearchEngine] = Field(None, description="Search engine to use")
    use_cache: bool = Field(True, description="Use cached results")


class ScrapeRequest(BaseModel):
    """Content scraping request."""
    url: str = Field(..., description="URL to scrape")


class ScrapeMultipleRequest(BaseModel):
    """Multiple URL scraping request."""
    urls: List[str] = Field(..., description="URLs to scrape")
    max_concurrent: int = Field(5, ge=1, le=10, description="Max concurrent requests")


class SynthesizeRequest(BaseModel):
    """Learning synthesis request."""
    problem: str = Field(..., description="Problem description or error message")
    search_query: Optional[str] = Field(None, description="Override search query")
    max_search_results: int = Field(10, ge=1, le=20, description="Max search results")
    max_scrape_pages: int = Field(3, ge=1, le=10, description="Max pages to scrape")
    context: Optional[str] = Field(None, description="Additional context")


class CacheQueryRequest(BaseModel):
    """Cache query request."""
    query: str = Field(..., description="Query to check in cache")


class CacheSimilarRequest(BaseModel):
    """Similar cache entries request."""
    query: str = Field(..., description="Query for similarity search")
    threshold: float = Field(0.7, ge=0.0, le=1.0, description="Similarity threshold")
    max_results: int = Field(5, ge=1, le=20, description="Maximum results")


# ================== Global Instances ==================

_searcher: Optional[WebSearcher] = None
_scraper: Optional[ContentScraper] = None
_cache: Optional[SolutionCache] = None
_synthesizer: Optional[LearningSynthesizer] = None


async def get_searcher() -> WebSearcher:
    """Get or create web searcher instance."""
    global _searcher
    if _searcher is None:
        _searcher = await create_web_searcher()
    return _searcher


async def get_scraper() -> ContentScraper:
    """Get or create content scraper instance."""
    global _scraper
    if _scraper is None:
        _scraper = await create_content_scraper()
    return _scraper


def get_cache() -> SolutionCache:
    """Get or create solution cache instance."""
    global _cache
    if _cache is None:
        _cache = create_solution_cache()
    return _cache


async def get_synthesizer() -> LearningSynthesizer:
    """Get or create learning synthesizer instance."""
    global _synthesizer
    if _synthesizer is None:
        cache = get_cache()
        _synthesizer = await create_learning_synthesizer(cache=cache)
    return _synthesizer


# ================== Endpoints ==================

@router.post("/search")
async def search_web(request: SearchRequest) -> Dict[str, Any]:
    """
    Perform web search.

    Searches the web using configured search engine and returns ranked results.
    """
    searcher = await get_searcher()

    query = SearchQuery(
        query=request.query,
        max_results=request.max_results,
    )

    try:
        results = await searcher.search(
            query=query,
            engine=request.engine,
            use_cache=request.use_cache,
        )

        return {
            "query": request.query,
            "results": [r.to_dict() for r in results],
            "total": len(results),
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}"
        )


@router.post("/scrape")
async def scrape_url(request: ScrapeRequest) -> Dict[str, Any]:
    """
    Scrape content from a URL.

    Extracts clean text, code snippets, and metadata from the page.
    """
    scraper = await get_scraper()

    try:
        content = await scraper.scrape(request.url)

        if not content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Failed to scrape URL: {request.url}"
            )

        return content.to_dict()

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Scraping failed: {str(e)}"
        )


@router.post("/scrape/multiple")
async def scrape_multiple_urls(request: ScrapeMultipleRequest) -> Dict[str, Any]:
    """
    Scrape content from multiple URLs concurrently.

    Returns successfully scraped content from all URLs.
    """
    scraper = await get_scraper()

    try:
        contents = await scraper.scrape_multiple(
            urls=request.urls,
            max_concurrent=request.max_concurrent,
        )

        return {
            "requested": len(request.urls),
            "successful": len(contents),
            "results": [c.to_dict() for c in contents],
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Scraping failed: {str(e)}"
        )


@router.post("/synthesize")
async def synthesize_learning(request: SynthesizeRequest) -> Dict[str, Any]:
    """
    Synthesize learning from research.

    Performs web search, scrapes relevant pages, and synthesizes
    an actionable solution using LLM.
    """
    searcher = await get_searcher()
    scraper = await get_scraper()
    synthesizer = await get_synthesizer()

    try:
        # Perform search
        search_query_str = request.search_query or request.problem
        search_query = SearchQuery(
            query=search_query_str,
            max_results=request.max_search_results,
        )

        search_results = await searcher.search(search_query)

        # Scrape top results
        urls_to_scrape = [r.url for r in search_results[:request.max_scrape_pages]]
        scraped_content = await scraper.scrape_multiple(urls_to_scrape, max_concurrent=3)

        # Synthesize solution
        solution = await synthesizer.synthesize(
            problem=request.problem,
            search_results=search_results,
            scraped_content=scraped_content,
            context=request.context,
        )

        return solution.to_dict()

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Synthesis failed: {str(e)}"
        )


@router.get("/cache/{query}")
async def get_cached_solution(query: str) -> Dict[str, Any]:
    """
    Get cached solution for a query.

    Returns cached learning/solution if available and fresh.
    """
    cache = get_cache()

    entry = cache.get(query)

    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No cached solution found"
        )

    return {
        "query": query,
        "entry": entry.to_dict(),
    }


@router.post("/cache/similar")
async def find_similar_cached(request: CacheSimilarRequest) -> Dict[str, Any]:
    """
    Find similar cached solutions.

    Returns cached solutions similar to the query based on content similarity.
    """
    cache = get_cache()

    results = cache.find_similar(
        query=request.query,
        threshold=request.threshold,
        max_results=request.max_results,
    )

    return {
        "query": request.query,
        "threshold": request.threshold,
        "results": [
            {
                "entry": entry.to_dict(),
                "similarity": similarity,
            }
            for entry, similarity in results
        ],
        "total": len(results),
    }


@router.delete("/cache/{query}")
async def delete_cached_solution(query: str) -> Dict[str, Any]:
    """
    Delete a cached solution.

    Removes the cached entry for the specified query.
    """
    cache = get_cache()

    cache.delete(query)

    return {
        "success": True,
        "message": f"Deleted cache entry for: {query}",
    }


@router.delete("/cache")
async def clear_cache(entry_type: Optional[CacheEntryType] = None) -> Dict[str, Any]:
    """
    Clear cache entries.

    Optionally specify entry_type to clear only specific types.
    """
    cache = get_cache()

    cache.clear(entry_type=entry_type)

    return {
        "success": True,
        "message": f"Cleared cache{' for type: ' + entry_type.value if entry_type else ''}",
    }


@router.post("/cache/clear-expired")
async def clear_expired_cache() -> Dict[str, Any]:
    """
    Clear expired cache entries.

    Removes all entries that have exceeded their TTL.
    """
    cache = get_cache()

    removed = cache.clear_expired()

    return {
        "success": True,
        "removed": removed,
        "message": f"Removed {removed} expired entries",
    }


@router.get("/cache/stats")
async def get_cache_statistics() -> Dict[str, Any]:
    """
    Get cache statistics.

    Returns information about cache size, usage, and most accessed entries.
    """
    cache = get_cache()

    stats = cache.get_statistics()

    return stats


@router.get("/health")
async def research_health_check() -> Dict[str, Any]:
    """
    Health check for research subsystem.

    Returns status of all research components.
    """
    cache = get_cache()
    stats = cache.get_statistics()

    return {
        "status": "healthy",
        "components": {
            "searcher": "initialized" if _searcher else "not_initialized",
            "scraper": "initialized" if _scraper else "not_initialized",
            "cache": "initialized",
            "synthesizer": "initialized" if _synthesizer else "not_initialized",
        },
        "cache_stats": {
            "total_entries": stats["total_entries"],
            "total_accesses": stats["total_accesses"],
        },
    }
