"""
Research module - Web research and learning for AutoCoder.

Provides intelligent web search, content scraping, solution caching,
and LLM-powered learning synthesis.
"""

from app.research.searcher import (
    WebSearcher,
    SearchQuery,
    SearchResult,
    SearchEngine,
    ResultRelevance,
    create_web_searcher,
)
from app.research.scraper import (
    ContentScraper,
    ScrapedContent,
    CodeSnippet,
    ContentType,
    create_content_scraper,
)
from app.research.cache import (
    SolutionCache,
    CacheEntry,
    CacheEntryType,
    create_solution_cache,
)
from app.research.learning import (
    LearningSynthesizer,
    LearnedSolution,
    SolutionConfidence,
    create_learning_synthesizer,
)

__all__ = [
    # Searcher
    "WebSearcher",
    "SearchQuery",
    "SearchResult",
    "SearchEngine",
    "ResultRelevance",
    "create_web_searcher",
    # Scraper
    "ContentScraper",
    "ScrapedContent",
    "CodeSnippet",
    "ContentType",
    "create_content_scraper",
    # Cache
    "SolutionCache",
    "CacheEntry",
    "CacheEntryType",
    "create_solution_cache",
    # Learning
    "LearningSynthesizer",
    "LearnedSolution",
    "SolutionConfidence",
    "create_learning_synthesizer",
]
