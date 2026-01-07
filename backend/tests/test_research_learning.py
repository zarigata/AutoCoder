"""
Unit tests for Learning Synthesis module.

Tests LLM-powered learning synthesis including:
- Solution synthesis from multiple sources
- Solution validation
- Caching of learned solutions
- Fallback handling
"""

import pytest
import json
from unittest.mock import AsyncMock, MagicMock, patch

from app.research.learning import (
    LearningSynthesizer,
    LearnedSolution,
    SolutionConfidence,
)
from app.research.searcher import SearchResult, ResultRelevance
from app.research.scraper import ScrapedContent, CodeSnippet, ContentType
from app.research.cache import SolutionCache
from app.llm.router import LLMResponse


@pytest.fixture
def mock_cache(tmp_path):
    """Create mock solution cache."""
    db_path = tmp_path / "test_cache.db"
    return SolutionCache(db_path=db_path)


@pytest.fixture
async def synthesizer(mock_cache):
    """Create learning synthesizer instance."""
    return LearningSynthesizer(cache=mock_cache, llm_model="test-model")


class TestLearnedSolution:
    """Test LearnedSolution class."""

    def test_initialization(self):
        """Test learned solution initialization."""
        solution = LearnedSolution(
            problem="Test problem",
            solution="Test solution",
            explanation="Test explanation",
        )

        assert solution.problem == "Test problem"
        assert solution.solution == "Test solution"
        assert solution.explanation == "Test explanation"
        assert solution.confidence == SolutionConfidence.MEDIUM
        assert len(solution.code_examples) == 0
        assert len(solution.sources) == 0

    def test_to_dict(self):
        """Test conversion to dictionary."""
        solution = LearnedSolution(
            problem="Test problem",
            solution="Test solution",
            explanation="Test explanation",
            code_examples=[
                CodeSnippet(code="print('test')", language="python")
            ],
            sources=["https://example.com"],
            confidence=SolutionConfidence.HIGH,
        )

        data = solution.to_dict()

        assert data["problem"] == "Test problem"
        assert data["solution"] == "Test solution"
        assert data["explanation"] == "Test explanation"
        assert len(data["code_examples"]) == 1
        assert len(data["sources"]) == 1
        assert data["confidence"] == "high"


class TestLearningSynthesizer:
    """Test LearningSynthesizer class."""

    def test_initialization(self, mock_cache):
        """Test synthesizer initialization."""
        synth = LearningSynthesizer(cache=mock_cache, llm_model="test-model")

        assert synth.cache == mock_cache
        assert synth.llm_model == "test-model"

    def test_create_fallback_solution(self, synthesizer):
        """Test fallback solution creation."""
        search_results = [
            SearchResult(
                title="Test Result",
                url="https://example.com",
                snippet="This is a solution to the problem",
                relevance=ResultRelevance.HIGH,
            )
        ]

        scraped_content = [
            ScrapedContent(
                url="https://example.com",
                title="Test Page",
                text_content="Detailed explanation here",
                code_snippets=[
                    CodeSnippet(code="print('hello')", language="python")
                ],
            )
        ]

        solution = synthesizer._create_fallback_solution(
            "test problem",
            search_results,
            scraped_content,
        )

        assert solution.problem == "test problem"
        assert solution.solution  # Should have some solution
        assert solution.confidence == SolutionConfidence.LOW
        assert len(solution.sources) > 0
        assert len(solution.code_examples) > 0

    def test_cache_solution(self, synthesizer, mock_cache):
        """Test caching learned solution."""
        solution = LearnedSolution(
            problem="test problem",
            solution="test solution",
            explanation="test explanation",
            confidence=SolutionConfidence.HIGH,
            sources=["https://example.com"],
        )

        synthesizer._cache_solution("test problem", solution)

        # Verify cached
        cached = mock_cache.get("test problem")
        assert cached is not None

        cached_data = json.loads(cached.content)
        assert cached_data["solution"] == "test solution"
        assert cached_data["confidence"] == "high"

    @pytest.mark.asyncio
    async def test_synthesize_with_cache_hit(self, synthesizer, mock_cache):
        """Test synthesis returns cached result if available."""
        # Pre-populate cache
        cached_data = {
            "solution": "cached solution",
            "explanation": "cached explanation",
            "confidence": "high",
            "sources": ["https://cached.com"],
            "code_examples": [],
        }

        mock_cache.set(
            query="test problem",
            content=json.dumps(cached_data),
            entry_type=mock_cache._generate_key("test problem").__class__,  # CacheEntryType.LEARNING
        )

        # Import after setting up mock
        from app.research.cache import CacheEntryType
        mock_cache.set(
            query="test problem",
            content=json.dumps(cached_data),
            entry_type=CacheEntryType.LEARNING,
        )

        result = await synthesizer.synthesize(
            problem="test problem",
            search_results=[],
            scraped_content=[],
        )

        assert result.solution == "cached solution"
        assert result.confidence == SolutionConfidence.HIGH

    @pytest.mark.asyncio
    @patch('app.research.learning.get_llm_router')
    async def test_synthesize_success(self, mock_router_getter, synthesizer):
        """Test successful synthesis with LLM."""
        # Mock LLM response
        mock_router = MagicMock()
        mock_response = LLMResponse(
            content=json.dumps({
                "problem_summary": "Test problem",
                "solution_steps": ["Step 1", "Step 2"],
                "explanation": "This works because...",
                "best_practices": ["Practice 1"],
                "code_example": "print('solution')",
                "confidence": "high"
            }),
            model="test-model",
            tokens_used=100,
            cost=0.01,
        )

        mock_router.generate = AsyncMock(return_value=mock_response)
        mock_router_getter.return_value = mock_router

        search_results = [
            SearchResult(
                title="Test",
                url="https://example.com",
                snippet="Test snippet",
            )
        ]

        result = await synthesizer.synthesize(
            problem="test problem",
            search_results=search_results,
            scraped_content=[],
        )

        assert "Step 1" in result.solution
        assert "Step 2" in result.solution
        assert result.explanation == "This works because..."
        assert result.confidence == SolutionConfidence.HIGH
        assert len(result.code_examples) > 0

    @pytest.mark.asyncio
    @patch('app.research.learning.get_llm_router')
    async def test_synthesize_with_json_in_markdown(self, mock_router_getter, synthesizer):
        """Test synthesis handles JSON in markdown code blocks."""
        mock_router = MagicMock()
        mock_response = LLMResponse(
            content="""```json
{
    "problem_summary": "Test",
    "solution_steps": ["Step 1"],
    "explanation": "Explanation",
    "best_practices": [],
    "code_example": "",
    "confidence": "medium"
}
```""",
            model="test-model",
            tokens_used=100,
            cost=0.01,
        )

        mock_router.generate = AsyncMock(return_value=mock_response)
        mock_router_getter.return_value = mock_router

        result = await synthesizer.synthesize(
            problem="test",
            search_results=[],
            scraped_content=[],
        )

        assert result.solution
        assert result.confidence == SolutionConfidence.MEDIUM

    @pytest.mark.asyncio
    @patch('app.research.learning.get_llm_router')
    async def test_synthesize_llm_error_fallback(self, mock_router_getter, synthesizer):
        """Test synthesis falls back on LLM error."""
        mock_router = MagicMock()
        mock_router.generate = AsyncMock(side_effect=Exception("LLM error"))
        mock_router_getter.return_value = mock_router

        search_results = [
            SearchResult(
                title="Fallback",
                url="https://example.com",
                snippet="Fallback solution",
            )
        ]

        result = await synthesizer.synthesize(
            problem="test",
            search_results=search_results,
            scraped_content=[],
        )

        # Should return fallback solution
        assert result.solution
        assert result.confidence == SolutionConfidence.LOW

    @pytest.mark.asyncio
    @patch('app.research.learning.get_llm_router')
    async def test_validate_solution_success(self, mock_router_getter, synthesizer):
        """Test solution validation."""
        mock_router = MagicMock()
        mock_response = LLMResponse(
            content=json.dumps({
                "is_valid": True,
                "issues": [],
                "improvements": ["Could add error handling"],
                "confidence": "high"
            }),
            model="test-model",
            tokens_used=50,
            cost=0.005,
        )

        mock_router.generate = AsyncMock(return_value=mock_response)
        mock_router_getter.return_value = mock_router

        solution = LearnedSolution(
            problem="test",
            solution="test solution",
            explanation="test",
        )

        validation = await synthesizer.validate_solution(
            problem="test problem",
            solution=solution,
        )

        assert validation["is_valid"] is True
        assert len(validation["issues"]) == 0
        assert len(validation["improvements"]) > 0
        assert validation["confidence"] == "high"

    @pytest.mark.asyncio
    @patch('app.research.learning.get_llm_router')
    async def test_validate_solution_with_issues(self, mock_router_getter, synthesizer):
        """Test validation detects issues."""
        mock_router = MagicMock()
        mock_response = LLMResponse(
            content=json.dumps({
                "is_valid": False,
                "issues": ["Security vulnerability", "Deprecated API"],
                "improvements": [],
                "confidence": "high"
            }),
            model="test-model",
            tokens_used=50,
            cost=0.005,
        )

        mock_router.generate = AsyncMock(return_value=mock_response)
        mock_router_getter.return_value = mock_router

        solution = LearnedSolution(
            problem="test",
            solution="bad solution",
            explanation="test",
        )

        validation = await synthesizer.validate_solution(
            problem="test problem",
            solution=solution,
        )

        assert validation["is_valid"] is False
        assert len(validation["issues"]) == 2

    @pytest.mark.asyncio
    @patch('app.research.learning.get_llm_router')
    async def test_validate_solution_error_handling(self, mock_router_getter, synthesizer):
        """Test validation error handling."""
        mock_router = MagicMock()
        mock_router.generate = AsyncMock(side_effect=Exception("Validation error"))
        mock_router_getter.return_value = mock_router

        solution = LearnedSolution(
            problem="test",
            solution="test solution",
            explanation="test",
        )

        validation = await synthesizer.validate_solution(
            problem="test",
            solution=solution,
        )

        # Should return safe defaults on error
        assert validation["is_valid"] is True
        assert validation["confidence"] == "low"


@pytest.mark.integration
class TestLearningSynthesizerIntegration:
    """Integration tests for learning synthesis."""

    @pytest.mark.asyncio
    async def test_end_to_end_synthesis(self, tmp_path):
        """Test complete synthesis workflow."""
        # This would require actual LLM, so we skip in unit tests
        # but structure is here for integration testing
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
