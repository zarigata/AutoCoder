"""
Multi-Agent Code Review System.

Coordinates multiple specialized agents to perform comprehensive code reviews
covering security, performance, code quality, and best practices.
"""

import asyncio
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional

from app.agents.base import AgentContext, AgentResult, AgentType
from app.agents.orchestrator import get_orchestrator
from app.storage.models import Task, TaskStatus, TaskType


class ReviewCategory(str, Enum):
    """Categories of code review."""

    SECURITY = "security"
    PERFORMANCE = "performance"
    CODE_QUALITY = "code_quality"
    ARCHITECTURE = "architecture"
    DOCUMENTATION = "documentation"
    TESTING = "testing"


@dataclass
class ReviewResult:
    """Result from a single review category."""

    category: ReviewCategory
    agent_type: AgentType
    score: float  # 0.0 to 5.0
    issues: List[Dict[str, Any]]  # List of issues found
    recommendations: List[str]
    passed: bool
    details: str
    llm_response: Optional[Any] = None


@dataclass
class CodeReviewReport:
    """Complete code review report from all agents."""

    overall_score: float  # Average of all scores
    passed: bool  # True if all reviews passed minimum threshold
    review_results: List[ReviewResult]
    summary: str
    critical_issues: List[Dict[str, Any]]
    action_items: List[Dict[str, Any]]
    metadata: Dict[str, Any]


class MultiAgentCodeReviewer:
    """
    Coordinates multiple agents to perform comprehensive code reviews.
    """

    def __init__(self, min_passing_score: float = 3.5):
        """
        Initialize code reviewer.

        Args:
            min_passing_score: Minimum score (0-5) for a review to pass
        """
        self.orchestrator = get_orchestrator()
        self.min_passing_score = min_passing_score

    async def review_code(
        self,
        code: str,
        files: List[str],
        context: AgentContext,
        categories: Optional[List[ReviewCategory]] = None,
    ) -> CodeReviewReport:
        """
        Perform comprehensive multi-agent code review.

        Args:
            code: Code to review
            files: List of file paths
            context: Agent context
            categories: Specific categories to review (None = all)

        Returns:
            CodeReviewReport with results from all agents
        """
        # Default to all categories if not specified
        if categories is None:
            categories = list(ReviewCategory)

        # Create review tasks for each category
        review_tasks = []
        for category in categories:
            task = self._create_review_task(category, code, files, context)
            review_tasks.append((category, task, context))

        # Execute all reviews in parallel
        review_results = await self._execute_reviews_parallel(review_tasks)

        # Generate comprehensive report
        report = self._generate_report(review_results, code, files)

        return report

    def _create_review_task(
        self,
        category: ReviewCategory,
        code: str,
        files: List[str],
        context: AgentContext,
    ) -> Task:
        """Create a review task for a specific category."""
        category_descriptions = {
            ReviewCategory.SECURITY: "Perform security review to identify vulnerabilities",
            ReviewCategory.PERFORMANCE: "Analyze performance and identify optimization opportunities",
            ReviewCategory.CODE_QUALITY: "Review code quality, style, and best practices",
            ReviewCategory.ARCHITECTURE: "Evaluate architectural decisions and design patterns",
            ReviewCategory.DOCUMENTATION: "Review documentation quality and completeness",
            ReviewCategory.TESTING: "Assess test coverage and quality",
        }

        return Task(
            id=f"review-{category.value}",
            title=f"{category.value.title()} Review",
            description=category_descriptions[category],
            task_type=TaskType.REVIEW,
            status=TaskStatus.IN_PROGRESS,
        )

    async def _execute_reviews_parallel(
        self, review_tasks: List[tuple]
    ) -> List[ReviewResult]:
        """Execute all review tasks in parallel."""
        coroutines = []
        for category, task, context in review_tasks:
            coroutines.append(self._execute_single_review(category, task, context))

        results = await asyncio.gather(*coroutines, return_exceptions=True)

        # Handle exceptions
        review_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                # Create failed review result
                category = review_tasks[i][0]
                review_results.append(
                    ReviewResult(
                        category=category,
                        agent_type=self._get_agent_for_category(category),
                        score=0.0,
                        issues=[
                            {
                                "severity": "critical",
                                "message": f"Review failed: {str(result)}",
                            }
                        ],
                        recommendations=["Fix review execution error"],
                        passed=False,
                        details=str(result),
                    )
                )
            else:
                review_results.append(result)

        return review_results

    async def _execute_single_review(
        self, category: ReviewCategory, task: Task, context: AgentContext
    ) -> ReviewResult:
        """Execute a single review for a specific category."""
        # Get appropriate agent for this category
        agent_type = self._get_agent_for_category(category)

        # Update context with review-specific data
        context.task = task
        context.task_data["review_category"] = category.value
        context.task_data["code_to_review"] = context.task_data.get("code", "")
        context.task_data["files_to_review"] = context.task_data.get("files", [])

        # Execute review with appropriate agent
        agent_result = await self.orchestrator.execute_task(
            task=task, context=context, preferred_agent=agent_type
        )

        # Parse result into ReviewResult
        review_result = self._parse_review_result(
            category, agent_type, agent_result, context
        )

        return review_result

    def _get_agent_for_category(self, category: ReviewCategory) -> AgentType:
        """Map review category to appropriate agent type."""
        category_agent_mapping = {
            ReviewCategory.SECURITY: AgentType.SECURITY,
            ReviewCategory.PERFORMANCE: AgentType.PERFORMANCE,
            ReviewCategory.CODE_QUALITY: AgentType.CODER,
            ReviewCategory.ARCHITECTURE: AgentType.ARCHITECTURE,
            ReviewCategory.DOCUMENTATION: AgentType.DOCUMENTATION,
            ReviewCategory.TESTING: AgentType.TESTER,
        }
        return category_agent_mapping.get(category, AgentType.CODER)

    def _parse_review_result(
        self,
        category: ReviewCategory,
        agent_type: AgentType,
        agent_result: AgentResult,
        context: AgentContext,
    ) -> ReviewResult:
        """Parse agent result into ReviewResult."""
        if not agent_result.success:
            return ReviewResult(
                category=category,
                agent_type=agent_type,
                score=0.0,
                issues=[
                    {
                        "severity": "critical",
                        "message": agent_result.error_message or "Review failed",
                    }
                ],
                recommendations=["Retry review"],
                passed=False,
                details=agent_result.error_message or "",
                llm_response=agent_result.llm_response,
            )

        # Extract structured data from agent output
        # (In practice, agents should return structured data in artifacts)
        issues = agent_result.artifacts.get("issues", [])
        recommendations = agent_result.artifacts.get("recommendations", [])
        score = agent_result.artifacts.get("score", 3.0)

        # If no structured data, try to extract from text
        if not issues and agent_result.output:
            issues = self._extract_issues_from_text(agent_result.output)
        if not recommendations and agent_result.output:
            recommendations = self._extract_recommendations_from_text(
                agent_result.output
            )

        passed = score >= self.min_passing_score and len(
            [i for i in issues if i.get("severity") == "critical"]
        ) == 0

        return ReviewResult(
            category=category,
            agent_type=agent_type,
            score=score,
            issues=issues,
            recommendations=recommendations,
            passed=passed,
            details=agent_result.output,
            llm_response=agent_result.llm_response,
        )

    def _extract_issues_from_text(self, text: str) -> List[Dict[str, Any]]:
        """Extract issues from unstructured review text."""
        # Simple heuristic extraction
        # In practice, this should be more sophisticated
        issues = []
        lines = text.split("\n")

        severity_keywords = {
            "critical": ["critical", "severe", "vulnerability", "security risk"],
            "high": ["high", "important", "significant"],
            "medium": ["medium", "moderate"],
            "low": ["low", "minor", "cosmetic"],
        }

        for line in lines:
            line_lower = line.lower()
            if any(
                keyword in line_lower
                for keywords in severity_keywords.values()
                for keyword in keywords
            ):
                # Determine severity
                severity = "medium"
                for sev, keywords in severity_keywords.items():
                    if any(keyword in line_lower for keyword in keywords):
                        severity = sev
                        break

                issues.append({"severity": severity, "message": line.strip()})

        return issues

    def _extract_recommendations_from_text(self, text: str) -> List[str]:
        """Extract recommendations from unstructured review text."""
        recommendations = []
        lines = text.split("\n")

        for line in lines:
            line_lower = line.lower()
            if any(
                keyword in line_lower
                for keyword in ["recommend", "suggest", "should", "consider"]
            ):
                recommendations.append(line.strip())

        return recommendations

    def _generate_report(
        self,
        review_results: List[ReviewResult],
        code: str,
        files: List[str],
    ) -> CodeReviewReport:
        """Generate comprehensive code review report."""
        # Calculate overall score
        if review_results:
            overall_score = sum(r.score for r in review_results) / len(review_results)
        else:
            overall_score = 0.0

        # Check if review passed
        passed = all(r.passed for r in review_results)

        # Collect critical issues
        critical_issues = []
        for result in review_results:
            critical_issues.extend(
                [
                    {
                        "category": result.category.value,
                        "agent": result.agent_type.value,
                        **issue,
                    }
                    for issue in result.issues
                    if issue.get("severity") == "critical"
                ]
            )

        # Collect action items (high priority recommendations)
        action_items = []
        for result in review_results:
            if not result.passed:
                action_items.append(
                    {
                        "category": result.category.value,
                        "priority": "high",
                        "description": f"Address {result.category.value} issues",
                        "recommendations": result.recommendations[:3],  # Top 3
                    }
                )

        # Generate summary
        summary = self._generate_summary(review_results, overall_score, passed)

        return CodeReviewReport(
            overall_score=overall_score,
            passed=passed,
            review_results=review_results,
            summary=summary,
            critical_issues=critical_issues,
            action_items=action_items,
            metadata={
                "files_reviewed": files,
                "lines_of_code": len(code.split("\n")),
                "review_count": len(review_results),
            },
        )

    def _generate_summary(
        self, review_results: List[ReviewResult], overall_score: float, passed: bool
    ) -> str:
        """Generate human-readable summary."""
        status = "PASSED" if passed else "FAILED"
        summary_parts = [
            f"Code Review {status}",
            f"Overall Score: {overall_score:.1f}/5.0",
            f"",
            f"Category Breakdown:",
        ]

        for result in review_results:
            status_icon = "✅" if result.passed else "❌"
            summary_parts.append(
                f"{status_icon} {result.category.value.title()}: {result.score:.1f}/5.0 "
                f"({len(result.issues)} issues)"
            )

        return "\n".join(summary_parts)


# Create singleton instance
_code_reviewer: Optional[MultiAgentCodeReviewer] = None


def get_code_reviewer() -> MultiAgentCodeReviewer:
    """Get global code reviewer instance (singleton)."""
    global _code_reviewer
    if _code_reviewer is None:
        _code_reviewer = MultiAgentCodeReviewer()
    return _code_reviewer
