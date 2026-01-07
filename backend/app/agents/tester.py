"""
Tester Agent - Generates and executes tests.
Creates comprehensive test suites and validates code functionality.
"""

import asyncio
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.agents.base import (
    AgentCapability,
    AgentContext,
    AgentResult,
    AgentType,
    BaseAgent,
)
from app.llm.base import LLMProvider, TaskComplexity
from app.storage.models import TaskType


class TesterAgent(BaseAgent):
    """
    Agent responsible for test generation and execution.

    Specializes in:
    - Generating unit tests
    - Generating integration tests
    - Running test suites
    - Analyzing test results
    - Identifying test gaps
    """

    def __init__(self):
        """Initialize tester agent."""
        super().__init__(
            agent_type=AgentType.TESTER,
            capabilities=[
                AgentCapability.TEST_GENERATION,
                AgentCapability.TEST_EXECUTION,
                AgentCapability.CODE_ANALYSIS,
            ],
            preferred_llm=None,  # Let router decide (can use Ollama)
            default_complexity=TaskComplexity.MEDIUM,
        )

    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute testing task.

        Args:
            context: Contains code to test and test requirements

        Returns:
            AgentResult with test results
        """
        await self.validate_context(context)

        task = context.task
        workspace_path = context.workspace_path

        # Determine if we're generating tests or running them
        mode = context.task_data.get("mode", "generate_and_run")  # generate_and_run, generate_only, run_only

        try:
            if mode in ["generate_and_run", "generate_only"]:
                # Generate tests
                test_result = await self._generate_tests(context)

                if not test_result.success:
                    return test_result

                # Extract test files
                test_files = test_result.files_created + test_result.files_modified

            else:
                # Run existing tests
                test_files = context.task_data.get("test_files", [])

            if mode in ["generate_and_run", "run_only"] and test_files:
                # Execute tests
                execution_result = await self._run_tests(workspace_path, test_files)

                return self.create_result(
                    success=execution_result["success"],
                    output=self._format_test_output(execution_result),
                    files_created=test_result.files_created if mode == "generate_and_run" else [],
                    files_modified=test_result.files_modified if mode == "generate_and_run" else [],
                    artifacts={
                        "test_results": execution_result,
                        "tests_passed": execution_result.get("passed", 0),
                        "tests_failed": execution_result.get("failed", 0),
                        "coverage": execution_result.get("coverage", 0.0),
                    },
                    llm_response=test_result.llm_response if mode == "generate_and_run" else None,
                )
            else:
                # Only generation, no execution
                return test_result

        except Exception as e:
            return self.create_result(
                success=False, output="", error_message=f"Testing failed: {str(e)}"
            )

    async def _generate_tests(self, context: AgentContext) -> AgentResult:
        """
        Generate test code using LLM.

        Args:
            context: Execution context

        Returns:
            AgentResult with generated tests
        """
        # Extract context
        code_to_test = context.task_data.get("code_to_test", "")
        test_framework = context.task_data.get("test_framework", "pytest")  # pytest, unittest, jest, etc.
        test_type = context.task_data.get("test_type", "unit")  # unit, integration, e2e
        files_to_test = context.task_data.get("files_to_test", [])

        system_prompt = self._get_testing_system_prompt(test_framework, test_type)
        user_prompt = self._build_testing_prompt(
            code_to_test=code_to_test,
            files_to_test=files_to_test,
            test_framework=test_framework,
            test_type=test_type,
        )

        # Generate tests
        response = await self.generate_with_llm(
            prompt=user_prompt,
            system_prompt=system_prompt,
            complexity=TaskComplexity.MEDIUM,
            task_type="testing",
            max_tokens=8192,
            temperature=0.3,
        )

        # Extract test code
        test_code_blocks = self._extract_test_code(response.content)

        # Write test files
        workspace_path = context.workspace_path
        files_created = []

        for file_path, code_content in test_code_blocks.items():
            full_path = os.path.join(workspace_path, file_path)

            # Create directories
            os.makedirs(os.path.dirname(full_path), exist_ok=True)

            # Write test file
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(code_content)

            files_created.append(file_path)

        output_summary = f"Generated {len(files_created)} test file(s):\n"
        for f in files_created:
            output_summary += f"  - {f}\n"

        return self.create_result(
            success=True,
            output=output_summary,
            files_created=files_created,
            artifacts={"test_code": test_code_blocks},
            llm_response=response,
        )

    async def _run_tests(
        self, workspace_path: str, test_files: List[str]
    ) -> Dict[str, Any]:
        """
        Execute test files and return results.

        Args:
            workspace_path: Project workspace path
            test_files: List of test files to run

        Returns:
            Test results dictionary
        """
        # Detect test framework
        framework = self._detect_test_framework(workspace_path)

        if framework == "pytest":
            return await self._run_pytest(workspace_path, test_files)
        elif framework == "unittest":
            return await self._run_unittest(workspace_path, test_files)
        elif framework == "jest":
            return await self._run_jest(workspace_path, test_files)
        else:
            return {
                "success": False,
                "error": f"Unsupported test framework: {framework}",
                "passed": 0,
                "failed": 0,
                "output": "",
            }

    def _detect_test_framework(self, workspace_path: str) -> str:
        """Detect which test framework to use."""
        # Check for pytest
        if os.path.exists(os.path.join(workspace_path, "pytest.ini")) or \
           os.path.exists(os.path.join(workspace_path, "pyproject.toml")):
            return "pytest"

        # Check for package.json (Jest/Node)
        package_json = os.path.join(workspace_path, "package.json")
        if os.path.exists(package_json):
            return "jest"

        # Default to pytest for Python
        return "pytest"

    async def _run_pytest(
        self, workspace_path: str, test_files: List[str]
    ) -> Dict[str, Any]:
        """Run pytest tests."""
        try:
            # Run pytest with coverage
            cmd = ["pytest", "-v", "--tb=short"] + test_files

            process = await asyncio.create_subprocess_exec(
                *cmd,
                cwd=workspace_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await process.communicate()
            output = stdout.decode() + stderr.decode()

            # Parse results
            passed, failed = self._parse_pytest_output(output)

            return {
                "success": process.returncode == 0,
                "passed": passed,
                "failed": failed,
                "output": output,
                "framework": "pytest",
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "passed": 0,
                "failed": 0,
                "output": "",
            }

    async def _run_unittest(
        self, workspace_path: str, test_files: List[str]
    ) -> Dict[str, Any]:
        """Run unittest tests."""
        try:
            cmd = ["python", "-m", "unittest", "-v"] + test_files

            process = await asyncio.create_subprocess_exec(
                *cmd,
                cwd=workspace_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await process.communicate()
            output = stdout.decode() + stderr.decode()

            passed, failed = self._parse_unittest_output(output)

            return {
                "success": process.returncode == 0,
                "passed": passed,
                "failed": failed,
                "output": output,
                "framework": "unittest",
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "passed": 0,
                "failed": 0,
                "output": "",
            }

    async def _run_jest(
        self, workspace_path: str, test_files: List[str]
    ) -> Dict[str, Any]:
        """Run Jest tests."""
        try:
            cmd = ["npm", "test", "--", "--verbose"] + test_files

            process = await asyncio.create_subprocess_exec(
                *cmd,
                cwd=workspace_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await process.communicate()
            output = stdout.decode() + stderr.decode()

            passed, failed = self._parse_jest_output(output)

            return {
                "success": process.returncode == 0,
                "passed": passed,
                "failed": failed,
                "output": output,
                "framework": "jest",
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "passed": 0,
                "failed": 0,
                "output": "",
            }

    def _parse_pytest_output(self, output: str) -> Tuple[int, int]:
        """Parse pytest output to extract passed/failed counts."""
        # Look for: "5 passed, 2 failed"
        match = re.search(r"(\d+) passed", output)
        passed = int(match.group(1)) if match else 0

        match = re.search(r"(\d+) failed", output)
        failed = int(match.group(1)) if match else 0

        return passed, failed

    def _parse_unittest_output(self, output: str) -> Tuple[int, int]:
        """Parse unittest output."""
        # Look for: "Ran 10 tests"
        match = re.search(r"Ran (\d+) test", output)
        total = int(match.group(1)) if match else 0

        # Look for failures
        match = re.search(r"FAILED \(.*?failures=(\d+)", output)
        failed = int(match.group(1)) if match else 0

        passed = total - failed
        return passed, failed

    def _parse_jest_output(self, output: str) -> Tuple[int, int]:
        """Parse Jest output."""
        match = re.search(r"Tests:\s+(\d+) passed", output)
        passed = int(match.group(1)) if match else 0

        match = re.search(r"(\d+) failed", output)
        failed = int(match.group(1)) if match else 0

        return passed, failed

    def _get_testing_system_prompt(
        self, test_framework: str, test_type: str
    ) -> str:
        """Get system prompt for test generation."""
        return f"""You are an expert software tester specializing in comprehensive test coverage.

Test Framework: {test_framework}
Test Type: {test_type}

Key principles:
1. Write thorough, meaningful tests
2. Test both happy paths and edge cases
3. Include error handling tests
4. Test boundary conditions
5. Use descriptive test names
6. Follow AAA pattern (Arrange, Act, Assert)
7. Mock external dependencies
8. Aim for high code coverage

Output Format:
For each test file, use this format:

```filename: tests/test_example.py
# Test code here
import pytest

def test_example():
    # Arrange
    # Act
    # Assert
    pass
```

IMPORTANT:
- Use ```filename: format for each test file
- Write complete, runnable tests
- Include all necessary imports and fixtures
- Add docstrings explaining what each test validates
- Return ONLY code blocks, no explanatory text outside blocks"""

    def _build_testing_prompt(
        self,
        code_to_test: str,
        files_to_test: List[str],
        test_framework: str,
        test_type: str,
    ) -> str:
        """Build prompt for test generation."""
        prompt = f"""Generate comprehensive {test_type} tests using {test_framework}.

CODE TO TEST:
```
{code_to_test}
```

FILES TO TEST:
{chr(10).join(f'- {f}' for f in files_to_test) if files_to_test else 'See code above'}

Requirements:
1. Create complete test coverage for all functions/classes
2. Test normal cases, edge cases, and error conditions
3. Use appropriate assertions
4. Include setup/teardown if needed
5. Follow {test_framework} best practices

Generate test files with the ```filename: format."""

        return prompt

    def _extract_test_code(self, response: str) -> Dict[str, str]:
        """Extract test code blocks from response."""
        code_blocks = {}

        # Pattern: ```filename: path/to/test_file.py
        pattern = r"```filename:\s*([^\n]+)\n(.*?)```"
        matches = re.findall(pattern, response, re.DOTALL)

        for file_path, code_content in matches:
            code_blocks[file_path.strip()] = code_content.strip()

        return code_blocks

    def _format_test_output(self, results: Dict[str, Any]) -> str:
        """Format test results for display."""
        output = "Test Execution Results\n"
        output += "=" * 50 + "\n\n"

        if results.get("error"):
            output += f"❌ Error: {results['error']}\n"
            return output

        passed = results.get("passed", 0)
        failed = results.get("failed", 0)
        total = passed + failed

        if results.get("success"):
            output += f"✅ All tests passed!\n\n"
        else:
            output += f"❌ Some tests failed\n\n"

        output += f"Framework: {results.get('framework', 'unknown')}\n"
        output += f"Total: {total} tests\n"
        output += f"Passed: {passed} ✅\n"
        output += f"Failed: {failed} ❌\n"

        if results.get("coverage"):
            output += f"Coverage: {results['coverage']:.1f}%\n"

        output += "\n" + "=" * 50 + "\n\n"
        output += "Detailed Output:\n"
        output += results.get("output", "")

        return output
