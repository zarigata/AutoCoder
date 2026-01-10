"""
Comprehensive Testing Framework for Agents.

Provides automated testing capabilities for all specialized agents including
unit tests, integration tests, and end-to-end tests.
"""

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Callable
from enum import Enum

from app.agents.base import AgentContext, AgentResult, AgentType, BaseAgent
from app.agents.orchestrator import get_orchestrator
from app.storage.models import Task, TaskStatus, TaskType


class TestType(str, Enum):
    """Types of tests."""

    UNIT = "unit"
    INTEGRATION = "integration"
    END_TO_END = "end_to_end"
    PERFORMANCE = "performance"


class TestStatus(str, Enum):
    """Test execution status."""

    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass
class TestCase:
    """Individual test case definition."""

    name: str
    description: str
    test_type: TestType
    agent_type: AgentType
    setup: Optional[Callable] = None
    teardown: Optional[Callable] = None
    input_data: Dict[str, Any] = None
    expected_output: Any = None
    timeout: int = 30  # seconds

    def __post_init__(self):
        if self.input_data is None:
            self.input_data = {}


@dataclass
class TestResult:
    """Result from executing a test case."""

    test_case: TestCase
    status: TestStatus
    execution_time: float
    output: Any = None
    error_message: Optional[str] = None
    agent_result: Optional[AgentResult] = None
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class TestSuiteResult:
    """Results from an entire test suite."""

    suite_name: str
    total_tests: int
    passed: int
    failed: int
    skipped: int
    errors: int
    total_time: float
    test_results: List[TestResult]
    coverage: Optional[Dict[str, Any]] = None

    @property
    def success_rate(self) -> float:
        if self.total_tests == 0:
            return 0.0
        return self.passed / self.total_tests


class AgentTestFramework:
    """
    Comprehensive testing framework for all agents.
    """

    def __init__(self):
        self.orchestrator = get_orchestrator()
        self.test_suites: Dict[str, List[TestCase]] = {}
        self.test_history: List[TestSuiteResult] = []

    def register_test_suite(self, suite_name: str, test_cases: List[TestCase]):
        """Register a test suite with test cases."""
        self.test_suites[suite_name] = test_cases

    async def run_test_suite(
        self,
        suite_name: str,
        parallel: bool = True,
    ) -> TestSuiteResult:
        """
        Run a complete test suite.

        Args:
            suite_name: Name of the test suite to run
            parallel: Whether to run tests in parallel

        Returns:
            TestSuiteResult with all test outcomes
        """
        if suite_name not in self.test_suites:
            raise ValueError(f"Test suite '{suite_name}' not found")

        test_cases = self.test_suites[suite_name]
        start_time = datetime.now()

        print(f"\n🧪 Running Test Suite: {suite_name}")
        print(f"   Total Tests: {len(test_cases)}")
        print(f"   Mode: {'Parallel' if parallel else 'Sequential'}\n")

        # Run tests
        if parallel:
            results = await self._run_tests_parallel(test_cases)
        else:
            results = await self._run_tests_sequential(test_cases)

        # Calculate statistics
        total_time = (datetime.now() - start_time).total_seconds()
        passed = sum(1 for r in results if r.status == TestStatus.PASSED)
        failed = sum(1 for r in results if r.status == TestStatus.FAILED)
        skipped = sum(1 for r in results if r.status == TestStatus.SKIPPED)
        errors = sum(1 for r in results if r.status == TestStatus.ERROR)

        suite_result = TestSuiteResult(
            suite_name=suite_name,
            total_tests=len(test_cases),
            passed=passed,
            failed=failed,
            skipped=skipped,
            errors=errors,
            total_time=total_time,
            test_results=results,
        )

        # Print summary
        self._print_test_summary(suite_result)

        # Store in history
        self.test_history.append(suite_result)

        return suite_result

    async def run_all_suites(self, parallel: bool = True) -> List[TestSuiteResult]:
        """Run all registered test suites."""
        results = []

        for suite_name in self.test_suites.keys():
            result = await self.run_test_suite(suite_name, parallel)
            results.append(result)

        return results

    async def _run_tests_parallel(self, test_cases: List[TestCase]) -> List[TestResult]:
        """Run test cases in parallel."""
        coroutines = [self._run_single_test(tc) for tc in test_cases]
        results = await asyncio.gather(*coroutines, return_exceptions=True)

        # Handle exceptions
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                final_results.append(TestResult(
                    test_case=test_cases[i],
                    status=TestStatus.ERROR,
                    execution_time=0.0,
                    error_message=str(result),
                ))
            else:
                final_results.append(result)

        return final_results

    async def _run_tests_sequential(self, test_cases: List[TestCase]) -> List[TestResult]:
        """Run test cases sequentially."""
        results = []

        for test_case in test_cases:
            result = await self._run_single_test(test_case)
            results.append(result)

        return results

    async def _run_single_test(self, test_case: TestCase) -> TestResult:
        """Execute a single test case."""
        start_time = datetime.now()

        try:
            # Setup
            if test_case.setup:
                await test_case.setup()

            # Create test context
            context = self._create_test_context(test_case)

            # Create test task
            task = Task(
                id=f"test-{test_case.name}",
                title=test_case.name,
                description=test_case.description,
                task_type=self._get_task_type_for_agent(test_case.agent_type),
                status=TaskStatus.IN_PROGRESS,
            )
            context.task = task

            # Execute with timeout
            try:
                agent_result = await asyncio.wait_for(
                    self.orchestrator.execute_task(
                        task=task,
                        context=context,
                        preferred_agent=test_case.agent_type,
                    ),
                    timeout=test_case.timeout
                )
            except asyncio.TimeoutError:
                return TestResult(
                    test_case=test_case,
                    status=TestStatus.FAILED,
                    execution_time=(datetime.now() - start_time).total_seconds(),
                    error_message=f"Test timed out after {test_case.timeout}s",
                )

            # Validate result
            status = self._validate_result(test_case, agent_result)

            # Teardown
            if test_case.teardown:
                await test_case.teardown()

            execution_time = (datetime.now() - start_time).total_seconds()

            return TestResult(
                test_case=test_case,
                status=status,
                execution_time=execution_time,
                output=agent_result.output,
                agent_result=agent_result,
                metadata={
                    "agent_type": test_case.agent_type.value,
                    "test_type": test_case.test_type.value,
                },
            )

        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            return TestResult(
                test_case=test_case,
                status=TestStatus.ERROR,
                execution_time=execution_time,
                error_message=str(e),
            )

    def _create_test_context(self, test_case: TestCase) -> AgentContext:
        """Create agent context for test case."""
        return AgentContext(
            task=None,  # Will be set later
            project_id="test-project",
            project_path="/tmp/test-project",
            workspace_path="/tmp/test-workspace",
            execution_id="test-execution",
            task_data=test_case.input_data,
            previous_results=[],
            metadata={"test_mode": True},
        )

    def _get_task_type_for_agent(self, agent_type: AgentType) -> TaskType:
        """Map agent type to task type."""
        mapping = {
            AgentType.PLANNING: TaskType.PLANNING,
            AgentType.CODER: TaskType.CODING,
            AgentType.TESTER: TaskType.TESTING,
            AgentType.DEBUGGER: TaskType.DEBUGGING,
            AgentType.RESEARCH: TaskType.RESEARCH,
            AgentType.DOCUMENTATION: TaskType.DOCUMENTATION,
            AgentType.SECURITY: TaskType.SECURITY_SCAN,
            AgentType.PERFORMANCE: TaskType.PERFORMANCE_TEST,
        }
        return mapping.get(agent_type, TaskType.CODING)

    def _validate_result(self, test_case: TestCase, agent_result: AgentResult) -> TestStatus:
        """Validate agent result against expected output."""
        if not agent_result.success:
            return TestStatus.FAILED

        # If expected output specified, compare
        if test_case.expected_output is not None:
            if isinstance(test_case.expected_output, dict):
                # Check if all expected keys/values present
                for key, value in test_case.expected_output.items():
                    if key not in agent_result.artifacts:
                        return TestStatus.FAILED
                    if value is not None and agent_result.artifacts[key] != value:
                        return TestStatus.FAILED
            elif isinstance(test_case.expected_output, str):
                # Check if expected string in output
                if test_case.expected_output not in agent_result.output:
                    return TestStatus.FAILED

        return TestStatus.PASSED

    def _print_test_summary(self, result: TestSuiteResult):
        """Print test suite summary."""
        print(f"\n{'='*60}")
        print(f"Test Suite: {result.suite_name}")
        print(f"{'='*60}")
        print(f"Total Tests:   {result.total_tests}")
        print(f"✅ Passed:     {result.passed}")
        print(f"❌ Failed:     {result.failed}")
        print(f"⏭️  Skipped:    {result.skipped}")
        print(f"💥 Errors:     {result.errors}")
        print(f"⏱️  Total Time: {result.total_time:.2f}s")
        print(f"📊 Success Rate: {result.success_rate:.1%}")
        print(f"{'='*60}\n")

        # Print failed tests details
        if result.failed > 0 or result.errors > 0:
            print("Failed Tests:")
            for tr in result.test_results:
                if tr.status in [TestStatus.FAILED, TestStatus.ERROR]:
                    print(f"  ❌ {tr.test_case.name}: {tr.error_message or 'Assertion failed'}")
            print()

    def create_default_test_suites(self):
        """Create default test suites for all agents."""

        # Planning Agent Tests
        planning_tests = [
            TestCase(
                name="test_plan_generation",
                description="Test plan generation from requirements",
                test_type=TestType.UNIT,
                agent_type=AgentType.PLANNING,
                input_data={
                    "requirements": "Build a simple REST API with user authentication",
                },
                expected_output={"plan_phases": None},  # Just check key exists
            ),
            TestCase(
                name="test_plan_breakdown",
                description="Test task breakdown",
                test_type=TestType.UNIT,
                agent_type=AgentType.PLANNING,
                input_data={
                    "requirements": "Create a todo app",
                },
            ),
        ]
        self.register_test_suite("planning_agent", planning_tests)

        # Coder Agent Tests
        coder_tests = [
            TestCase(
                name="test_function_generation",
                description="Test function code generation",
                test_type=TestType.UNIT,
                agent_type=AgentType.CODER,
                input_data={
                    "task_description": "Create a function to calculate fibonacci numbers",
                    "language": "python",
                },
                expected_output="def fibonacci",
            ),
            TestCase(
                name="test_class_generation",
                description="Test class generation",
                test_type=TestType.UNIT,
                agent_type=AgentType.CODER,
                input_data={
                    "task_description": "Create a User class with name and email",
                    "language": "python",
                },
                expected_output="class User",
            ),
        ]
        self.register_test_suite("coder_agent", coder_tests)

        # Tester Agent Tests
        tester_tests = [
            TestCase(
                name="test_test_generation",
                description="Test generation of unit tests",
                test_type=TestType.UNIT,
                agent_type=AgentType.TESTER,
                input_data={
                    "code_to_test": "def add(a, b): return a + b",
                    "mode": "generate",
                },
                expected_output="test_",
            ),
        ]
        self.register_test_suite("tester_agent", tester_tests)

        # Architecture Agent Tests
        architecture_tests = [
            TestCase(
                name="test_architecture_design",
                description="Test architecture design generation",
                test_type=TestType.UNIT,
                agent_type=AgentType.ARCHITECTURE,
                input_data={
                    "requirements": "Design a microservices e-commerce system",
                },
                expected_output="architecture",
            ),
        ]
        self.register_test_suite("architecture_agent", architecture_tests)

        # Security Agent Tests
        security_tests = [
            TestCase(
                name="test_security_scan",
                description="Test security vulnerability scanning",
                test_type=TestType.UNIT,
                agent_type=AgentType.SECURITY,
                input_data={
                    "code_to_scan": "password = 'hardcoded123'",
                },
            ),
        ]
        self.register_test_suite("security_agent", security_tests)

        # Performance Agent Tests
        performance_tests = [
            TestCase(
                name="test_performance_analysis",
                description="Test performance analysis",
                test_type=TestType.UNIT,
                agent_type=AgentType.PERFORMANCE,
                input_data={
                    "code_to_analyze": "for i in range(1000000): list.append(i)",
                },
            ),
        ]
        self.register_test_suite("performance_agent", performance_tests)

        # Documentation Agent Tests
        documentation_tests = [
            TestCase(
                name="test_documentation_generation",
                description="Test documentation generation",
                test_type=TestType.UNIT,
                agent_type=AgentType.DOCUMENTATION,
                input_data={
                    "code": "def calculate_sum(numbers): return sum(numbers)",
                },
                expected_output="Args:",
            ),
        ]
        self.register_test_suite("documentation_agent", documentation_tests)

    def get_test_coverage_report(self) -> Dict[str, Any]:
        """Generate test coverage report."""
        if not self.test_history:
            return {"message": "No tests run yet"}

        total_suites = len(self.test_history)
        total_tests = sum(r.total_tests for r in self.test_history)
        total_passed = sum(r.passed for r in self.test_history)

        agent_coverage = {}
        for result in self.test_history:
            for test_result in result.test_results:
                agent = test_result.metadata.get("agent_type", "unknown")
                if agent not in agent_coverage:
                    agent_coverage[agent] = {"total": 0, "passed": 0}
                agent_coverage[agent]["total"] += 1
                if test_result.status == TestStatus.PASSED:
                    agent_coverage[agent]["passed"] += 1

        return {
            "total_suites": total_suites,
            "total_tests": total_tests,
            "total_passed": total_passed,
            "overall_success_rate": total_passed / total_tests if total_tests > 0 else 0.0,
            "agent_coverage": agent_coverage,
            "recent_suites": [
                {
                    "name": r.suite_name,
                    "success_rate": r.success_rate,
                    "total_time": r.total_time,
                }
                for r in self.test_history[-5:]  # Last 5 suites
            ],
        }


# Create singleton instance
_test_framework: Optional[AgentTestFramework] = None


def get_test_framework() -> AgentTestFramework:
    """Get global test framework instance (singleton)."""
    global _test_framework
    if _test_framework is None:
        _test_framework = AgentTestFramework()
        _test_framework.create_default_test_suites()
    return _test_framework
