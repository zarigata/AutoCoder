"""
Performance Benchmarking System.

Tracks and analyzes performance metrics for agents, LLM usage,
execution times, and system resources.
"""

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Callable
import psutil
import os


class MetricType(str, Enum):
    """Types of performance metrics."""

    EXECUTION_TIME = "execution_time"
    LLM_TOKENS = "llm_tokens"
    LLM_COST = "llm_cost"
    MEMORY_USAGE = "memory_usage"
    CPU_USAGE = "cpu_usage"
    AGENT_CALLS = "agent_calls"
    API_LATENCY = "api_latency"


@dataclass
class BenchmarkResult:
    """Result from a performance benchmark."""

    name: str
    metric_type: MetricType
    value: float
    unit: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceReport:
    """Comprehensive performance report."""

    start_time: datetime
    end_time: datetime
    total_duration: float
    metrics: List[BenchmarkResult]
    summary: Dict[str, Any]
    recommendations: List[str]


class PerformanceBenchmark:
    """
    Performance benchmarking system for measuring and optimizing performance.
    """

    def __init__(self):
        self.metrics: List[BenchmarkResult] = []
        self.benchmarks: Dict[str, List[float]] = {}
        self.process = psutil.Process(os.getpid())

    async def measure_execution_time(
        self,
        func: Callable,
        name: str,
        *args,
        **kwargs
    ) -> tuple[Any, BenchmarkResult]:
        """
        Measure execution time of a function.

        Args:
            func: Function to measure
            name: Name of the benchmark
            *args: Function arguments
            **kwargs: Function keyword arguments

        Returns:
            Tuple of (function result, benchmark result)
        """
        start_time = time.time()
        start_memory = self.process.memory_info().rss / 1024 / 1024  # MB

        try:
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)

            end_time = time.time()
            end_memory = self.process.memory_info().rss / 1024 / 1024  # MB

            execution_time = end_time - start_time
            memory_delta = end_memory - start_memory

            # Record execution time
            benchmark = BenchmarkResult(
                name=name,
                metric_type=MetricType.EXECUTION_TIME,
                value=execution_time,
                unit="seconds",
                metadata={
                    "memory_delta_mb": memory_delta,
                    "start_memory_mb": start_memory,
                    "end_memory_mb": end_memory,
                }
            )

            self.metrics.append(benchmark)
            self._record_benchmark(name, execution_time)

            return result, benchmark

        except Exception as e:
            end_time = time.time()
            execution_time = end_time - start_time

            benchmark = BenchmarkResult(
                name=name,
                metric_type=MetricType.EXECUTION_TIME,
                value=execution_time,
                unit="seconds",
                metadata={"error": str(e)}
            )

            self.metrics.append(benchmark)
            raise

    def measure_memory_usage(self, name: str) -> BenchmarkResult:
        """Measure current memory usage."""
        memory_mb = self.process.memory_info().rss / 1024 / 1024

        benchmark = BenchmarkResult(
            name=name,
            metric_type=MetricType.MEMORY_USAGE,
            value=memory_mb,
            unit="MB",
            metadata={
                "virtual_memory": psutil.virtual_memory().percent,
                "available_memory": psutil.virtual_memory().available / 1024 / 1024,
            }
        )

        self.metrics.append(benchmark)
        return benchmark

    def measure_cpu_usage(self, name: str, interval: float = 1.0) -> BenchmarkResult:
        """Measure CPU usage over an interval."""
        cpu_percent = self.process.cpu_percent(interval=interval)

        benchmark = BenchmarkResult(
            name=name,
            metric_type=MetricType.CPU_USAGE,
            value=cpu_percent,
            unit="percent",
            metadata={
                "system_cpu": psutil.cpu_percent(interval=0),
                "cpu_count": psutil.cpu_count(),
            }
        )

        self.metrics.append(benchmark)
        return benchmark

    def record_llm_usage(
        self,
        name: str,
        tokens: int,
        cost: float,
        provider: str,
        model: str
    ) -> BenchmarkResult:
        """Record LLM usage metrics."""
        token_benchmark = BenchmarkResult(
            name=name,
            metric_type=MetricType.LLM_TOKENS,
            value=tokens,
            unit="tokens",
            metadata={
                "provider": provider,
                "model": model,
                "cost": cost,
            }
        )

        cost_benchmark = BenchmarkResult(
            name=name,
            metric_type=MetricType.LLM_COST,
            value=cost,
            unit="USD",
            metadata={
                "provider": provider,
                "model": model,
                "tokens": tokens,
            }
        )

        self.metrics.append(token_benchmark)
        self.metrics.append(cost_benchmark)

        return token_benchmark

    def record_agent_call(
        self,
        agent_type: str,
        execution_time: float,
        success: bool
    ) -> BenchmarkResult:
        """Record agent call metrics."""
        benchmark = BenchmarkResult(
            name=f"agent_{agent_type}",
            metric_type=MetricType.AGENT_CALLS,
            value=execution_time,
            unit="seconds",
            metadata={
                "agent_type": agent_type,
                "success": success,
            }
        )

        self.metrics.append(benchmark)
        return benchmark

    def _record_benchmark(self, name: str, value: float):
        """Record benchmark value for statistical analysis."""
        if name not in self.benchmarks:
            self.benchmarks[name] = []
        self.benchmarks[name].append(value)

    def get_statistics(self, name: str) -> Dict[str, float]:
        """Get statistics for a named benchmark."""
        if name not in self.benchmarks:
            return {}

        values = self.benchmarks[name]
        if not values:
            return {}

        return {
            "count": len(values),
            "min": min(values),
            "max": max(values),
            "average": sum(values) / len(values),
            "total": sum(values),
        }

    def generate_report(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> PerformanceReport:
        """
        Generate comprehensive performance report.

        Args:
            start_time: Start time for report (None = beginning)
            end_time: End time for report (None = now)

        Returns:
            PerformanceReport with analysis and recommendations
        """
        if not start_time and self.metrics:
            start_time = self.metrics[0].timestamp
        elif not start_time:
            start_time = datetime.now()

        if not end_time:
            end_time = datetime.now()

        # Filter metrics by time range
        filtered_metrics = [
            m for m in self.metrics
            if start_time <= m.timestamp <= end_time
        ]

        total_duration = (end_time - start_time).total_seconds()

        # Calculate summary
        summary = self._calculate_summary(filtered_metrics)

        # Generate recommendations
        recommendations = self._generate_recommendations(summary)

        return PerformanceReport(
            start_time=start_time,
            end_time=end_time,
            total_duration=total_duration,
            metrics=filtered_metrics,
            summary=summary,
            recommendations=recommendations,
        )

    def _calculate_summary(self, metrics: List[BenchmarkResult]) -> Dict[str, Any]:
        """Calculate summary statistics from metrics."""
        summary = {
            "total_metrics": len(metrics),
            "by_type": {},
        }

        # Group by metric type
        by_type = {}
        for metric in metrics:
            metric_type = metric.metric_type.value
            if metric_type not in by_type:
                by_type[metric_type] = []
            by_type[metric_type].append(metric.value)

        # Calculate stats for each type
        for metric_type, values in by_type.items():
            if not values:
                continue

            summary["by_type"][metric_type] = {
                "count": len(values),
                "min": min(values),
                "max": max(values),
                "average": sum(values) / len(values),
                "total": sum(values),
            }

        # Calculate agent-specific stats
        agent_metrics = [m for m in metrics if m.metric_type == MetricType.AGENT_CALLS]
        if agent_metrics:
            agent_stats = {}
            for metric in agent_metrics:
                agent_type = metric.metadata.get("agent_type", "unknown")
                if agent_type not in agent_stats:
                    agent_stats[agent_type] = {
                        "calls": 0,
                        "total_time": 0,
                        "successes": 0,
                        "failures": 0,
                    }

                agent_stats[agent_type]["calls"] += 1
                agent_stats[agent_type]["total_time"] += metric.value
                if metric.metadata.get("success"):
                    agent_stats[agent_type]["successes"] += 1
                else:
                    agent_stats[agent_type]["failures"] += 1

            summary["agents"] = agent_stats

        # Calculate LLM stats
        llm_tokens = [m for m in metrics if m.metric_type == MetricType.LLM_TOKENS]
        llm_costs = [m for m in metrics if m.metric_type == MetricType.LLM_COST]

        if llm_tokens:
            summary["llm"] = {
                "total_tokens": sum(m.value for m in llm_tokens),
                "total_cost": sum(m.value for m in llm_costs),
                "calls": len(llm_tokens),
                "average_tokens_per_call": sum(m.value for m in llm_tokens) / len(llm_tokens),
                "average_cost_per_call": sum(m.value for m in llm_costs) / len(llm_costs) if llm_costs else 0,
            }

        return summary

    def _generate_recommendations(self, summary: Dict[str, Any]) -> List[str]:
        """Generate performance optimization recommendations."""
        recommendations = []

        # Check execution time
        if "execution_time" in summary.get("by_type", {}):
            avg_time = summary["by_type"]["execution_time"]["average"]
            if avg_time > 10.0:
                recommendations.append(
                    f"High average execution time ({avg_time:.2f}s). "
                    "Consider optimizing slow operations or using parallel execution."
                )

        # Check memory usage
        if "memory_usage" in summary.get("by_type", {}):
            avg_memory = summary["by_type"]["memory_usage"]["average"]
            max_memory = summary["by_type"]["memory_usage"]["max"]
            if max_memory > 1000:  # > 1GB
                recommendations.append(
                    f"High memory usage (max: {max_memory:.0f}MB). "
                    "Consider implementing memory-efficient data structures or streaming."
                )

        # Check CPU usage
        if "cpu_usage" in summary.get("by_type", {}):
            avg_cpu = summary["by_type"]["cpu_usage"]["average"]
            if avg_cpu > 80:
                recommendations.append(
                    f"High CPU usage ({avg_cpu:.1f}%). "
                    "Consider optimizing CPU-intensive operations or adding rate limiting."
                )

        # Check LLM costs
        if "llm" in summary:
            total_cost = summary["llm"]["total_cost"]
            if total_cost > 1.0:
                recommendations.append(
                    f"High LLM costs (${total_cost:.2f}). "
                    "Consider using cheaper models, caching responses, or reducing token usage."
                )

        # Check agent performance
        if "agents" in summary:
            for agent_type, stats in summary["agents"].items():
                failure_rate = stats["failures"] / stats["calls"] if stats["calls"] > 0 else 0
                if failure_rate > 0.1:  # > 10% failure rate
                    recommendations.append(
                        f"Agent '{agent_type}' has high failure rate ({failure_rate:.1%}). "
                        "Review error logs and improve error handling."
                    )

        if not recommendations:
            recommendations.append("Performance is within acceptable ranges. No critical issues detected.")

        return recommendations

    def print_report(self, report: PerformanceReport):
        """Print formatted performance report."""
        print("\n" + "=" * 70)
        print("PERFORMANCE REPORT")
        print("=" * 70)
        print(f"\nDuration: {report.start_time} to {report.end_time}")
        print(f"Total Time: {report.total_duration:.2f}s")
        print(f"Metrics Collected: {report.summary['total_metrics']}")

        # Print metrics by type
        print("\n" + "-" * 70)
        print("METRICS BY TYPE")
        print("-" * 70)
        for metric_type, stats in report.summary.get("by_type", {}).items():
            print(f"\n{metric_type.upper().replace('_', ' ')}:")
            print(f"  Count: {stats['count']}")
            print(f"  Average: {stats['average']:.4f}")
            print(f"  Min: {stats['min']:.4f}")
            print(f"  Max: {stats['max']:.4f}")
            print(f"  Total: {stats['total']:.4f}")

        # Print agent stats
        if "agents" in report.summary:
            print("\n" + "-" * 70)
            print("AGENT PERFORMANCE")
            print("-" * 70)
            for agent_type, stats in report.summary["agents"].items():
                success_rate = stats["successes"] / stats["calls"] if stats["calls"] > 0 else 0
                avg_time = stats["total_time"] / stats["calls"] if stats["calls"] > 0 else 0
                print(f"\n{agent_type.upper()}:")
                print(f"  Calls: {stats['calls']}")
                print(f"  Success Rate: {success_rate:.1%}")
                print(f"  Average Time: {avg_time:.4f}s")
                print(f"  Total Time: {stats['total_time']:.4f}s")

        # Print LLM stats
        if "llm" in report.summary:
            print("\n" + "-" * 70)
            print("LLM USAGE")
            print("-" * 70)
            llm = report.summary["llm"]
            print(f"  Total Calls: {llm['calls']}")
            print(f"  Total Tokens: {llm['total_tokens']:,.0f}")
            print(f"  Total Cost: ${llm['total_cost']:.4f}")
            print(f"  Avg Tokens/Call: {llm['average_tokens_per_call']:.0f}")
            print(f"  Avg Cost/Call: ${llm['average_cost_per_call']:.4f}")

        # Print recommendations
        print("\n" + "-" * 70)
        print("RECOMMENDATIONS")
        print("-" * 70)
        for i, rec in enumerate(report.recommendations, 1):
            print(f"\n{i}. {rec}")

        print("\n" + "=" * 70 + "\n")

    def clear(self):
        """Clear all metrics."""
        self.metrics.clear()
        self.benchmarks.clear()


# Create singleton instance
_performance_benchmark: Optional[PerformanceBenchmark] = None


def get_performance_benchmark() -> PerformanceBenchmark:
    """Get global performance benchmark instance (singleton)."""
    global _performance_benchmark
    if _performance_benchmark is None:
        _performance_benchmark = PerformanceBenchmark()
    return _performance_benchmark
