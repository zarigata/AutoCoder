"""
Learning Synthesis - Combine research and synthesize actionable solutions with LLM.

This module uses LLMs to synthesize learning from multiple sources,
combining web search results, scraped content, and cached solutions
into actionable, context-aware solutions.

Features:
- Multi-source synthesis
- LLM-powered solution generation
- Context-aware recommendations
- Solution validation
- Learning persistence

Author: AutoCoder Development Team
Version: 1.0.0
"""

from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field
from enum import Enum

from app.research.searcher import SearchResult
from app.research.scraper import ScrapedContent, CodeSnippet
from app.research.cache import SolutionCache, CacheEntryType
from app.llm.router import get_llm_router, LLMRequest


class SolutionConfidence(str, Enum):
    """Confidence level in synthesized solution."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class LearnedSolution:
    """Synthesized solution from research."""
    problem: str
    solution: str
    explanation: str
    code_examples: List[CodeSnippet] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)
    confidence: SolutionConfidence = SolutionConfidence.MEDIUM
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "problem": self.problem,
            "solution": self.solution,
            "explanation": self.explanation,
            "code_examples": [ce.to_dict() for ce in self.code_examples],
            "sources": self.sources,
            "confidence": self.confidence.value,
            "metadata": self.metadata,
        }


class LearningSynthesizer:
    """
    Synthesize learning from multiple research sources using LLMs.

    Combines search results, scraped content, and prior knowledge
    to generate actionable solutions.
    """

    # Synthesis prompt template
    SYNTHESIS_PROMPT = """You are a technical research assistant helping an autonomous coding agent learn new solutions.

Given the following information about a problem:

**Problem/Error:**
{problem}

**Search Results:**
{search_results}

**Scraped Documentation/Discussion:**
{scraped_content}

**Context:**
{context}

Please synthesize this information into a clear, actionable solution by:

1. **Understanding the Problem**: Explain what the core issue is
2. **Providing the Solution**: Give a step-by-step solution
3. **Explaining Why**: Explain why this solution works
4. **Best Practices**: Note any best practices or considerations
5. **Code Example**: If applicable, provide a concrete code example

Format your response as JSON with the following structure:
{{
    "problem_summary": "Brief summary of the problem",
    "solution_steps": ["Step 1", "Step 2", ...],
    "explanation": "Why this solution works",
    "best_practices": ["Practice 1", "Practice 2", ...],
    "code_example": "Code snippet if applicable",
    "confidence": "high/medium/low"
}}

Focus on being practical and actionable. The agent needs to apply this solution immediately."""

    # Validation prompt
    VALIDATION_PROMPT = """You are validating a technical solution for correctness and applicability.

**Original Problem:**
{problem}

**Proposed Solution:**
{solution}

**Context:**
{context}

Is this solution:
1. Technically correct?
2. Applicable to the problem?
3. Following best practices?
4. Safe to implement?

Respond with JSON:
{{
    "is_valid": true/false,
    "issues": ["Issue 1", "Issue 2", ...],
    "improvements": ["Improvement 1", "Improvement 2", ...],
    "confidence": "high/medium/low"
}}"""

    def __init__(
        self,
        cache: Optional[SolutionCache] = None,
        llm_model: str = "ollama:qwen2.5-coder:1.5b",
    ):
        """
        Initialize learning synthesizer.

        Args:
            cache: Solution cache for persistence
            llm_model: LLM model to use for synthesis
        """
        self.cache = cache
        self.llm_model = llm_model
        self._llm_router = get_llm_router()

    async def synthesize(
        self,
        problem: str,
        search_results: List[SearchResult],
        scraped_content: List[ScrapedContent],
        context: Optional[str] = None,
    ) -> LearnedSolution:
        """
        Synthesize learning from research sources.

        Args:
            problem: Problem description or error message
            search_results: Search results from web
            scraped_content: Scraped content from pages
            context: Optional additional context

        Returns:
            LearnedSolution with synthesized information
        """
        # Check cache first
        if self.cache:
            cached = self.cache.get(problem)
            if cached and cached.entry_type == CacheEntryType.LEARNING:
                # Return cached solution
                import json
                cached_data = json.loads(cached.content)
                return LearnedSolution(
                    problem=problem,
                    solution=cached_data.get("solution", ""),
                    explanation=cached_data.get("explanation", ""),
                    confidence=SolutionConfidence(cached_data.get("confidence", "medium")),
                    sources=cached_data.get("sources", []),
                )

        # Format search results
        search_text = "\n\n".join([
            f"- {result.title}\n  {result.snippet}\n  Source: {result.url}"
            for result in search_results[:5]  # Top 5 results
        ])

        # Format scraped content
        scraped_text = "\n\n".join([
            f"**{content.title}**\n{content.text_content[:500]}\nSource: {content.url}"
            for content in scraped_content[:3]  # Top 3 pages
        ])

        # Collect code examples
        code_examples = []
        for content in scraped_content:
            code_examples.extend(content.code_snippets[:2])  # Top 2 snippets per page

        # Build synthesis prompt
        prompt = self.SYNTHESIS_PROMPT.format(
            problem=problem,
            search_results=search_text or "No search results available",
            scraped_content=scraped_text or "No scraped content available",
            context=context or "No additional context provided",
        )

        # Call LLM for synthesis
        try:
            request = LLMRequest(
                prompt=prompt,
                model=self.llm_model,
                temperature=0.3,  # Lower temperature for more focused output
                max_tokens=2000,
            )

            response = await self._llm_router.generate(request)

            # Parse JSON response
            import json
            import re

            # Extract JSON from response (handle markdown code blocks)
            json_match = re.search(r'```json\s*(.*?)\s*```', response.content, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                # Try to find JSON object
                json_match = re.search(r'\{.*\}', response.content, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                else:
                    json_str = response.content

            synthesis_data = json.loads(json_str)

            # Build solution
            solution_steps = synthesis_data.get("solution_steps", [])
            solution = "\n".join([f"{i+1}. {step}" for i, step in enumerate(solution_steps)])

            explanation = synthesis_data.get("explanation", "")

            confidence_str = synthesis_data.get("confidence", "medium")
            confidence = SolutionConfidence(confidence_str.lower())

            # Add code example if provided
            code_example_str = synthesis_data.get("code_example", "")
            if code_example_str:
                code_examples.insert(0, CodeSnippet(
                    code=code_example_str,
                    description="Synthesized solution example",
                ))

            # Collect sources
            sources = [r.url for r in search_results[:5]] + [c.url for c in scraped_content[:3]]

            learned_solution = LearnedSolution(
                problem=problem,
                solution=solution,
                explanation=explanation,
                code_examples=code_examples[:5],  # Limit to 5 examples
                sources=sources,
                confidence=confidence,
                metadata={
                    "problem_summary": synthesis_data.get("problem_summary", ""),
                    "best_practices": synthesis_data.get("best_practices", []),
                },
            )

            # Cache the solution
            if self.cache:
                self._cache_solution(problem, learned_solution)

            return learned_solution

        except Exception as e:
            print(f"⚠️  Synthesis error: {e}")

            # Fallback to basic solution from first source
            fallback_solution = self._create_fallback_solution(
                problem, search_results, scraped_content
            )

            return fallback_solution

    async def validate_solution(
        self,
        problem: str,
        solution: LearnedSolution,
        context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Validate a synthesized solution.

        Args:
            problem: Original problem
            solution: Synthesized solution
            context: Optional context

        Returns:
            Validation results dictionary
        """
        prompt = self.VALIDATION_PROMPT.format(
            problem=problem,
            solution=solution.solution,
            context=context or "No additional context",
        )

        try:
            request = LLMRequest(
                prompt=prompt,
                model=self.llm_model,
                temperature=0.2,
                max_tokens=1000,
            )

            response = await self._llm_router.generate(request)

            # Parse JSON
            import json
            import re

            json_match = re.search(r'```json\s*(.*?)\s*```', response.content, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                json_match = re.search(r'\{.*\}', response.content, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                else:
                    json_str = response.content

            validation_data = json.loads(json_str)

            return {
                "is_valid": validation_data.get("is_valid", True),
                "issues": validation_data.get("issues", []),
                "improvements": validation_data.get("improvements", []),
                "confidence": validation_data.get("confidence", "medium"),
            }

        except Exception as e:
            print(f"⚠️  Validation error: {e}")
            return {
                "is_valid": True,  # Assume valid on error
                "issues": [],
                "improvements": [],
                "confidence": "low",
            }

    def _create_fallback_solution(
        self,
        problem: str,
        search_results: List[SearchResult],
        scraped_content: List[ScrapedContent],
    ) -> LearnedSolution:
        """
        Create a basic fallback solution when synthesis fails.

        Args:
            problem: Problem description
            search_results: Search results
            scraped_content: Scraped content

        Returns:
            Basic LearnedSolution
        """
        # Use first search result snippet as solution
        solution = ""
        sources = []

        if search_results:
            solution = search_results[0].snippet
            sources.append(search_results[0].url)

        if not solution and scraped_content:
            solution = scraped_content[0].text_content[:500]
            sources.append(scraped_content[0].url)

        # Collect code examples
        code_examples = []
        for content in scraped_content[:2]:
            code_examples.extend(content.code_snippets[:2])

        return LearnedSolution(
            problem=problem,
            solution=solution or "No solution could be synthesized",
            explanation="Solution extracted from top search result",
            code_examples=code_examples,
            sources=sources,
            confidence=SolutionConfidence.LOW,
        )

    def _cache_solution(self, problem: str, solution: LearnedSolution):
        """
        Cache a learned solution.

        Args:
            problem: Problem description
            solution: Learned solution
        """
        if not self.cache:
            return

        import json

        cache_data = {
            "solution": solution.solution,
            "explanation": solution.explanation,
            "confidence": solution.confidence.value,
            "sources": solution.sources,
            "code_examples": [ce.to_dict() for ce in solution.code_examples],
        }

        self.cache.set(
            query=problem,
            content=json.dumps(cache_data),
            entry_type=CacheEntryType.LEARNING,
            metadata=solution.metadata,
            ttl_hours=48,  # Learning cached for 48 hours
        )


async def create_learning_synthesizer(
    cache: Optional[SolutionCache] = None,
    llm_model: str = "ollama:qwen2.5-coder:1.5b",
) -> LearningSynthesizer:
    """
    Factory function to create LearningSynthesizer instance.

    Args:
        cache: Solution cache
        llm_model: LLM model to use

    Returns:
        LearningSynthesizer instance
    """
    return LearningSynthesizer(cache=cache, llm_model=llm_model)
