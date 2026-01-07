"""
Cost tracking for LLM usage across all providers.
Monitors usage, enforces budgets, and provides analytics.
"""

import uuid
from datetime import datetime
from typing import Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.base import LLMProvider, LLMResponse
from app.storage.database import get_session
from app.storage.models import LLMUsage, Project


class CostTracker:
    """
    Tracks LLM API usage and costs across all providers.
    Provides budget controls and usage analytics.
    """

    def __init__(self):
        """Initialize cost tracker."""
        self.session_costs: Dict[str, float] = {}  # In-memory cache for current session

    async def track_usage(
        self,
        response: LLMResponse,
        project_id: Optional[str] = None,
        task_id: Optional[str] = None,
        request_type: str = "general",
    ) -> str:
        """
        Track an LLM API usage event.

        Args:
            response: LLM response with usage data
            project_id: Optional project ID
            task_id: Optional task ID
            request_type: Type of request (e.g., "planning", "coding", "debugging")

        Returns:
            Usage record ID
        """
        usage_id = str(uuid.uuid4())

        async with get_session() as session:
            # Create usage record
            usage = LLMUsage(
                id=usage_id,
                project_id=project_id,
                task_id=task_id,
                provider=response.provider.value,
                model=response.model,
                tokens_input=response.tokens_input,
                tokens_output=response.tokens_output,
                cost=response.cost,
                request_type=request_type,
                success=response.success,
                error_message=response.error_message,
                timestamp=datetime.utcnow(),
            )

            session.add(usage)
            await session.flush()

            # Update session cache
            if project_id:
                if project_id not in self.session_costs:
                    self.session_costs[project_id] = 0.0
                self.session_costs[project_id] += response.cost

        return usage_id

    async def get_project_cost(self, project_id: str) -> float:
        """
        Get total cost for a project.

        Args:
            project_id: Project ID

        Returns:
            Total cost in USD
        """
        async with get_session() as session:
            # Query sum of costs for project
            result = await session.execute(
                select(LLMUsage).where(LLMUsage.project_id == project_id)
            )
            usage_records = result.scalars().all()

            total_cost = sum(record.cost for record in usage_records)
            return total_cost

    async def get_provider_usage_stats(self, project_id: Optional[str] = None) -> Dict:
        """
        Get usage statistics by provider.

        Args:
            project_id: Optional project ID to filter by

        Returns:
            Dictionary with usage stats per provider
        """
        async with get_session() as session:
            # Build query
            query = select(LLMUsage)
            if project_id:
                query = query.where(LLMUsage.project_id == project_id)

            result = await session.execute(query)
            records = result.scalars().all()

            # Aggregate by provider
            stats = {}
            for provider in LLMProvider:
                provider_records = [r for r in records if r.provider == provider.value]

                stats[provider.value] = {
                    "total_requests": len(provider_records),
                    "successful_requests": len([r for r in provider_records if r.success]),
                    "failed_requests": len([r for r in provider_records if not r.success]),
                    "total_tokens_input": sum(r.tokens_input for r in provider_records),
                    "total_tokens_output": sum(r.tokens_output for r in provider_records),
                    "total_cost": sum(r.cost for r in provider_records),
                }

            return stats

    async def check_budget_limit(
        self, project_id: str, max_cost: float
    ) -> tuple[bool, float]:
        """
        Check if project is within budget limit.

        Args:
            project_id: Project ID
            max_cost: Maximum allowed cost

        Returns:
            Tuple of (within_budget, current_cost)
        """
        current_cost = await self.get_project_cost(project_id)
        within_budget = current_cost < max_cost
        return (within_budget, current_cost)

    async def get_usage_breakdown(
        self, project_id: str
    ) -> Dict[str, Dict[str, float]]:
        """
        Get detailed usage breakdown by request type and provider.

        Args:
            project_id: Project ID

        Returns:
            Nested dictionary with usage breakdown
        """
        async with get_session() as session:
            result = await session.execute(
                select(LLMUsage).where(LLMUsage.project_id == project_id)
            )
            records = result.scalars().all()

            # Breakdown by request type
            breakdown = {}
            for record in records:
                req_type = record.request_type or "unknown"

                if req_type not in breakdown:
                    breakdown[req_type] = {
                        "total_requests": 0,
                        "total_cost": 0.0,
                        "total_tokens": 0,
                        "by_provider": {},
                    }

                breakdown[req_type]["total_requests"] += 1
                breakdown[req_type]["total_cost"] += record.cost
                breakdown[req_type]["total_tokens"] += (
                    record.tokens_input + record.tokens_output
                )

                # Provider breakdown within request type
                provider = record.provider
                if provider not in breakdown[req_type]["by_provider"]:
                    breakdown[req_type]["by_provider"][provider] = {
                        "requests": 0,
                        "cost": 0.0,
                    }

                breakdown[req_type]["by_provider"][provider]["requests"] += 1
                breakdown[req_type]["by_provider"][provider]["cost"] += record.cost

            return breakdown

    async def get_cost_summary(self, project_id: str) -> Dict:
        """
        Get comprehensive cost summary for a project.

        Args:
            project_id: Project ID

        Returns:
            Dictionary with cost summary
        """
        total_cost = await self.get_project_cost(project_id)
        provider_stats = await self.get_provider_usage_stats(project_id)
        breakdown = await self.get_usage_breakdown(project_id)

        return {
            "total_cost": total_cost,
            "provider_stats": provider_stats,
            "request_type_breakdown": breakdown,
        }


# Global cost tracker instance
cost_tracker = CostTracker()
