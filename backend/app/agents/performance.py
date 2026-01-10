"""
Performance Agent - Code efficiency and optimization.

Responsible for:
- Performance profiling
- Bottleneck identification
- Query optimization
- Caching strategies
- Load testing
"""

import asyncio
from typing import Any, Dict, List

from app.agents.base import (
    AgentCapability,
    AgentContext,
    AgentResult,
    AgentType,
    BaseAgent,
)
from app.llm.base import TaskComplexity


class PerformanceAgent(BaseAgent):
    """
    Agent specialized in performance analysis and optimization.
    """

    def __init__(self):
        super().__init__(
            agent_type=AgentType.PERFORMANCE,
            capabilities=[
                AgentCapability.PERFORMANCE_ANALYSIS,
                AgentCapability.OPTIMIZATION,
                AgentCapability.CODE_ANALYSIS,
                AgentCapability.REVIEW,
            ],
            default_complexity=TaskComplexity.HIGH,
        )

    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute performance task.

        Args:
            context: Task execution context

        Returns:
            AgentResult with performance analysis/optimizations
        """
        task = context.task

        try:
            task_name_lower = task.name.lower()

            if "profile" in task_name_lower or "analyze" in task_name_lower:
                result = await self._profile_performance(context)
            elif "optimize" in task_name_lower:
                result = await self._optimize_code(context)
            elif "query" in task_name_lower or "database" in task_name_lower:
                result = await self._optimize_queries(context)
            elif "cache" in task_name_lower:
                result = await self._implement_caching(context)
            elif "load" in task_name_lower or "stress" in task_name_lower:
                result = await self._create_load_tests(context)
            else:
                result = await self._profile_performance(context)

            return result

        except Exception as e:
            return AgentResult(
                success=False,
                output="",
                error_message=f"Performance task failed: {str(e)}",
            )

    async def _profile_performance(self, context: AgentContext) -> AgentResult:
        """
        Profile application performance and identify bottlenecks.

        Args:
            context: Task execution context

        Returns:
            AgentResult with performance analysis
        """
        prompt = f"""
You are a performance expert analyzing application performance.

Project Details: {context.task.description}
Tech Stack: {context.task_data.get('tech_stack', 'Not specified')}
Code Context: {context.task_data.get('code_context', '')}

Perform comprehensive performance analysis including:

1. **Performance Profiling Setup**
   - Profiling tool recommendations
   - How to set up profiling
   - Metrics to track

2. **CPU Performance**
   - CPU-intensive operations
   - Algorithmic complexity analysis
   - CPU bottlenecks
   - Optimization opportunities

3. **Memory Performance**
   - Memory usage patterns
   - Memory leaks detection
   - Large object allocations
   - Garbage collection impact
   - Memory optimization strategies

4. **I/O Performance**
   - File I/O operations
   - Network I/O
   - Database queries
   - API calls
   - Blocking operations

5. **Database Performance**
   - Slow queries identification
   - Missing indexes
   - N+1 query problems
   - Connection pooling
   - Query batching opportunities

6. **API Performance**
   - Response time analysis
   - Payload size optimization
   - Compression opportunities
   - Caching opportunities

7. **Frontend Performance** (if applicable)
   - Bundle size analysis
   - Render performance
   - Network requests
   - Asset optimization

8. **Concurrency & Parallelism**
   - Async/await usage
   - Thread pool optimization
   - Race conditions
   - Deadlocks

9. **Metrics & Benchmarks**
   - Response time targets
   - Throughput metrics
   - Resource utilization
   - Comparative benchmarks

10. **Recommendations**
    Priority-ranked optimization opportunities:
    - Quick wins (High impact, Low effort)
    - Major optimizations (High impact, High effort)
    - Minor improvements (Low impact, Low effort)

For each issue:
- Impact: High/Medium/Low
- Effort: High/Medium/Low
- Current performance
- Expected improvement
- Implementation approach

Provide a detailed performance analysis report.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.HIGH,
        )

        analysis = llm_response.content
        report_file = f"{context.workspace_path}/performance/analysis_report.md"

        return AgentResult(
            success=True,
            output=analysis,
            files_created=[report_file],
            metadata={
                "analysis_type": "performance_profiling",
                "report_file": report_file,
            },
            llm_response=llm_response,
        )

    async def _optimize_code(self, context: AgentContext) -> AgentResult:
        """
        Optimize code for better performance.

        Args:
            context: Task execution context

        Returns:
            AgentResult with optimized code
        """
        code_content = context.task_data.get("code", "")
        language = context.task_data.get("language", "python")

        prompt = f"""
You are a performance expert optimizing code.

Language: {language}
Code to Optimize: {code_content}
Performance Goals: {context.task.description}

Optimize the code for better performance:

1. **Algorithm Optimization**
   - Identify inefficient algorithms
   - Replace with better time complexity
   - Space-time tradeoffs

2. **Data Structure Optimization**
   - Choose optimal data structures
   - Reduce unnecessary copies
   - Use appropriate collections

3. **Loop Optimization**
   - Reduce loop iterations
   - Move invariant code outside loops
   - Use comprehensions/generators
   - Parallelize when possible

4. **Function Call Optimization**
   - Reduce function call overhead
   - Inline critical functions
   - Memoization opportunities

5. **I/O Optimization**
   - Batch I/O operations
   - Async I/O where appropriate
   - Buffer optimization

6. **Memory Optimization**
   - Reduce allocations
   - Reuse objects
   - Stream large data
   - Lazy evaluation

7. **Language-Specific Optimizations**
   - Use language features effectively
   - Built-in optimizations
   - JIT compilation considerations

Provide:
- Original code performance analysis
- Optimized code
- Performance comparison
- Benchmarking code
- Explanation of each optimization

Ensure optimizations don't sacrifice code readability unless necessary.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.HIGH,
        )

        optimized_code = llm_response.content

        return AgentResult(
            success=True,
            output=optimized_code,
            metadata={
                "optimization_type": "code_optimization",
                "language": language,
            },
            llm_response=llm_response,
        )

    async def _optimize_queries(self, context: AgentContext) -> AgentResult:
        """
        Optimize database queries.

        Args:
            context: Task execution context

        Returns:
            AgentResult with query optimizations
        """
        queries = context.task_data.get("queries", "")
        database_type = context.task_data.get("database", "postgresql")

        prompt = f"""
You are a database performance expert.

Database: {database_type}
Queries to Optimize: {queries}
Schema: {context.task_data.get('schema', 'Not provided')}

Optimize database queries including:

1. **Query Analysis**
   - Execution plan analysis
   - Slow query identification
   - Resource usage

2. **Index Optimization**
   - Missing indexes identification
   - Composite index recommendations
   - Index usage analysis
   - Unused index removal

3. **Query Rewriting**
   - Join optimization
   - Subquery elimination
   - Use of EXISTS vs IN
   - Avoid SELECT *
   - Proper WHERE clause ordering

4. **N+1 Query Problem**
   - Identify N+1 patterns
   - Eager loading strategies
   - Query batching

5. **Query Caching**
   - Cache opportunities
   - Cache invalidation strategy
   - Query result caching

6. **Connection Pooling**
   - Pool size optimization
   - Connection reuse
   - Timeout configuration

7. **Schema Optimization**
   - Normalization vs denormalization
   - Partitioning strategies
   - Archiving old data

8. **Bulk Operations**
   - Batch inserts/updates
   - Transaction optimization
   - Bulk loading strategies

For each optimization:
- Original query
- Optimized query
- Performance improvement estimate
- Indexes required
- Tradeoffs

Provide optimized queries and schema recommendations.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.HIGH,
        )

        query_optimizations = llm_response.content
        files_created = [
            f"{context.project_path}/db/optimizations.sql",
            f"{context.project_path}/docs/query_optimization.md",
        ]

        return AgentResult(
            success=True,
            output=query_optimizations,
            files_created=files_created,
            metadata={
                "optimization_type": "query_optimization",
                "database": database_type,
            },
            llm_response=llm_response,
        )

    async def _implement_caching(self, context: AgentContext) -> AgentResult:
        """
        Implement caching strategies.

        Args:
            context: Task execution context

        Returns:
            AgentResult with caching implementation
        """
        cache_type = context.task_data.get("cache_type", "redis")

        prompt = f"""
You are a caching expert implementing caching strategies.

Project Details: {context.task.description}
Cache Type: {cache_type}
Tech Stack: {context.task_data.get('tech_stack', '')}

Implement comprehensive caching including:

1. **Cache Strategy Selection**
   - Cache-aside
   - Write-through
   - Write-behind
   - Refresh-ahead
   - Strategy recommendation for use case

2. **Cache Layer Implementation**
   - Application-level caching
   - Database query caching
   - HTTP response caching
   - CDN caching
   - Browser caching

3. **Cache Configuration**
   - Cache size limits
   - Eviction policies (LRU, LFU, FIFO)
   - TTL (Time To Live) settings
   - Warm-up strategies

4. **Cache Key Design**
   - Naming conventions
   - Composite keys
   - Cache key generation
   - Namespace organization

5. **Cache Invalidation**
   - Invalidation strategies
   - Automatic invalidation
   - Manual invalidation API
   - Cascade invalidation

6. **Distributed Caching**
   - Redis/Memcached setup
   - Cache synchronization
   - Failover handling
   - Partitioning strategy

7. **Monitoring & Metrics**
   - Hit/miss ratio tracking
   - Cache size monitoring
   - Performance metrics
   - Alert configuration

8. **Code Implementation**
   - Caching decorators/middleware
   - Cache abstraction layer
   - Error handling
   - Fallback mechanisms

Provide complete caching implementation with code examples.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.MEDIUM,
        )

        caching_implementation = llm_response.content
        files_created = [
            f"{context.project_path}/cache/cache_manager.py",
            f"{context.project_path}/docs/caching_strategy.md",
        ]

        return AgentResult(
            success=True,
            output=caching_implementation,
            files_created=files_created,
            metadata={
                "implementation_type": "caching",
                "cache_type": cache_type,
            },
            llm_response=llm_response,
        )

    async def _create_load_tests(self, context: AgentContext) -> AgentResult:
        """
        Create load and stress tests.

        Args:
            context: Task execution context

        Returns:
            AgentResult with load testing code
        """
        test_tool = context.task_data.get("test_tool", "locust")

        prompt = f"""
You are a performance testing expert.

Project Details: {context.task.description}
Testing Tool: {test_tool}
API Endpoints: {context.task_data.get('endpoints', [])}

Create comprehensive load tests including:

1. **Load Test Scenarios**
   - Normal load (expected traffic)
   - Peak load (2-3x normal)
   - Stress test (beyond capacity)
   - Spike test (sudden traffic spike)
   - Endurance test (sustained load)

2. **Test Configuration**
   - Virtual users (gradual ramp-up)
   - Request rate
   - Test duration
   - Think time between requests

3. **User Scenarios**
   - Realistic user flows
   - Multiple concurrent scenarios
   - Different user types
   - Priority-weighted scenarios

4. **Metrics Collection**
   - Response time (p50, p95, p99)
   - Throughput (requests/second)
   - Error rate
   - Resource utilization
   - Custom business metrics

5. **Test Implementation**
   - Setup and teardown
   - Data generation
   - Authentication handling
   - Error handling
   - Result reporting

6. **Performance Thresholds**
   - Acceptable response times
   - Error rate limits
   - Resource usage limits
   - Pass/fail criteria

7. **CI/CD Integration**
   - Automated performance tests
   - Trend analysis
   - Performance regression detection

8. **Results Analysis**
   - Bottleneck identification
   - Capacity planning
   - Scalability recommendations

Provide complete load testing code and configuration.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.MEDIUM,
        )

        load_tests = llm_response.content
        files_created = [
            f"{context.project_path}/tests/load/locustfile.py",
            f"{context.project_path}/docs/load_testing.md",
        ]

        return AgentResult(
            success=True,
            output=load_tests,
            files_created=files_created,
            metadata={
                "test_type": "load_testing",
                "tool": test_tool,
            },
            llm_response=llm_response,
        )


# Create singleton instance
performance_agent = PerformanceAgent()
