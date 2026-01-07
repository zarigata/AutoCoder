"""
Debugger Agent - Analyzes and fixes errors.
Specializes in diagnosing issues and generating fixes.
"""

import os
import re
from typing import Any, Dict, List, Optional

from app.agents.base import (
    AgentCapability,
    AgentContext,
    AgentResult,
    AgentType,
    BaseAgent,
)
from app.llm.base import LLMProvider, TaskComplexity
from app.storage.models import TaskType


class DebuggerAgent(BaseAgent):
    """
    Agent responsible for error diagnosis and fixing.

    Specializes in:
    - Analyzing error messages and stack traces
    - Identifying root causes
    - Generating fixes
    - Verifying fixes work
    - Learning from errors (with research agent integration)
    """

    def __init__(self):
        """Initialize debugger agent."""
        super().__init__(
            agent_type=AgentType.DEBUGGER,
            capabilities=[
                AgentCapability.ERROR_DIAGNOSIS,
                AgentCapability.ERROR_FIXING,
                AgentCapability.CODE_ANALYSIS,
            ],
            preferred_llm=LLMProvider.CLAUDE,  # Prefer Claude for complex debugging
            default_complexity=TaskComplexity.HIGH,
        )

    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute debugging task.

        Args:
            context: Contains error information and code context

        Returns:
            AgentResult with diagnosis and fix
        """
        await self.validate_context(context)

        task = context.task
        workspace_path = context.workspace_path

        # Extract error context
        error_message = context.task_data.get("error_message", "")
        stack_trace = context.task_data.get("stack_trace", "")
        failing_code = context.task_data.get("failing_code", "")
        failed_test = context.task_data.get("failed_test", "")
        error_type = context.task_data.get("error_type", "unknown")  # syntax, runtime, logical, test_failure

        if not error_message and not stack_trace:
            return self.create_result(
                success=False,
                output="",
                error_message="No error information provided for debugging",
            )

        try:
            # Analyze and fix error
            result = await self._debug_and_fix(
                error_message=error_message,
                stack_trace=stack_trace,
                failing_code=failing_code,
                failed_test=failed_test,
                error_type=error_type,
                workspace_path=workspace_path,
                context=context,
            )

            return result

        except Exception as e:
            return self.create_result(
                success=False, output="", error_message=f"Debugging failed: {str(e)}"
            )

    async def _debug_and_fix(
        self,
        error_message: str,
        stack_trace: str,
        failing_code: str,
        failed_test: str,
        error_type: str,
        workspace_path: str,
        context: AgentContext,
    ) -> AgentResult:
        """
        Analyze error and generate fix.

        Args:
            error_message: Error message
            stack_trace: Full stack trace
            failing_code: Code that's failing
            failed_test: Test that failed (if applicable)
            error_type: Type of error
            workspace_path: Project workspace
            context: Execution context

        Returns:
            AgentResult with fix
        """
        # Step 1: Analyze error
        diagnosis = await self._analyze_error(
            error_message, stack_trace, failing_code, failed_test, error_type
        )

        # Step 2: Generate fix
        system_prompt = self._get_debugging_system_prompt()
        user_prompt = self._build_debugging_prompt(
            error_message=error_message,
            stack_trace=stack_trace,
            failing_code=failing_code,
            failed_test=failed_test,
            diagnosis=diagnosis,
        )

        response = await self.generate_with_llm(
            prompt=user_prompt,
            system_prompt=system_prompt,
            complexity=TaskComplexity.HIGH,
            task_type="debugging",
            max_tokens=8192,
            temperature=0.2,  # Low temperature for precise fixes
        )

        # Step 3: Extract and apply fixes
        fixes = self._extract_fixes(response.content)

        if not fixes:
            return self.create_result(
                success=False,
                output=diagnosis,
                error_message="Could not generate fix for the error",
                artifacts={"diagnosis": diagnosis},
            )

        # Apply fixes to files
        files_modified = []
        for file_path, fixed_code in fixes.items():
            full_path = os.path.join(workspace_path, file_path)

            if os.path.exists(full_path):
                # Backup original
                with open(full_path, "r", encoding="utf-8") as f:
                    original = f.read()

                # Write fix
                with open(full_path, "w", encoding="utf-8") as f:
                    f.write(fixed_code)

                files_modified.append(file_path)

        output = self._format_debug_output(diagnosis, fixes, files_modified)

        # Determine if we should trigger research for unknown errors
        needs_research = self._should_trigger_research(diagnosis, response.content)

        follow_up_tasks = []
        if needs_research:
            follow_up_tasks.append({
                "task_type": TaskType.RESEARCH,
                "description": f"Research solution for: {error_message}",
                "priority": "high",
            })

        return self.create_result(
            success=True,
            output=output,
            files_modified=files_modified,
            follow_up_tasks=follow_up_tasks,
            artifacts={
                "diagnosis": diagnosis,
                "fixes": fixes,
                "needs_research": needs_research,
            },
            llm_response=response,
            metadata={
                "error_type": error_type,
                "files_modified": len(files_modified),
            },
        )

    async def _analyze_error(
        self,
        error_message: str,
        stack_trace: str,
        failing_code: str,
        failed_test: str,
        error_type: str,
    ) -> str:
        """
        Perform initial error analysis.

        Args:
            error_message: Error message
            stack_trace: Stack trace
            failing_code: Failing code
            failed_test: Failed test
            error_type: Error type

        Returns:
            Diagnosis string
        """
        # Simple heuristic analysis
        diagnosis_parts = []

        diagnosis_parts.append(f"Error Type: {error_type}")

        # Check for common patterns
        if "ImportError" in error_message or "ModuleNotFoundError" in error_message:
            diagnosis_parts.append("Likely cause: Missing dependency or incorrect import path")

        elif "NameError" in error_message:
            diagnosis_parts.append("Likely cause: Undefined variable or function")

        elif "TypeError" in error_message:
            diagnosis_parts.append("Likely cause: Type mismatch or incorrect function arguments")

        elif "AttributeError" in error_message:
            diagnosis_parts.append("Likely cause: Accessing non-existent attribute or method")

        elif "SyntaxError" in error_message:
            diagnosis_parts.append("Likely cause: Invalid Python syntax")

        elif "IndentationError" in error_message:
            diagnosis_parts.append("Likely cause: Incorrect indentation")

        elif "AssertionError" in error_message:
            diagnosis_parts.append("Likely cause: Test expectation not met")

        else:
            diagnosis_parts.append("Likely cause: Requires detailed analysis")

        # Extract file and line from stack trace
        file_line_match = re.search(r'File "([^"]+)", line (\d+)', stack_trace)
        if file_line_match:
            file_path = file_line_match.group(1)
            line_num = file_line_match.group(2)
            diagnosis_parts.append(f"Location: {file_path}:{line_num}")

        return "\n".join(diagnosis_parts)

    def _get_debugging_system_prompt(self) -> str:
        """Get system prompt for debugging."""
        return """You are an expert software debugger with deep knowledge of error diagnosis and fixing.

Your role:
1. Analyze error messages and stack traces thoroughly
2. Identify root causes, not just symptoms
3. Generate precise, minimal fixes
4. Explain the fix clearly
5. Consider edge cases and side effects

Key principles:
- Fix the root cause, not the symptom
- Make minimal changes necessary
- Preserve existing functionality
- Add error handling where appropriate
- Include comments explaining non-obvious fixes

Output Format:
For each file to fix, use this format:

```filename: path/to/file.py
# Fixed code here
def example():
    # Fix: Added null check to prevent AttributeError
    if value is not None:
        return value.process()
    return None
```

Before code blocks, provide a brief explanation of:
1. What caused the error
2. Why your fix addresses it
3. Any side effects or considerations

IMPORTANT:
- Use ```filename: format for each fixed file
- Include the COMPLETE fixed file content, not just the changed lines
- Add comments near fixes explaining what was changed
- Return ONLY explanation + code blocks"""

    def _build_debugging_prompt(
        self,
        error_message: str,
        stack_trace: str,
        failing_code: str,
        failed_test: str,
        diagnosis: str,
    ) -> str:
        """Build debugging prompt."""
        prompt = f"""Debug and fix the following error:

ERROR MESSAGE:
{error_message}

STACK TRACE:
{stack_trace}

INITIAL DIAGNOSIS:
{diagnosis}

"""

        if failing_code:
            prompt += f"""FAILING CODE:
```
{failing_code}
```

"""

        if failed_test:
            prompt += f"""FAILED TEST:
```
{failed_test}
```

"""

        prompt += """Provide:
1. Root cause analysis
2. Explanation of the fix
3. Complete fixed code for all affected files

Use the ```filename: format for each file."""

        return prompt

    def _extract_fixes(self, response: str) -> Dict[str, str]:
        """
        Extract fixed code from response.

        Args:
            response: LLM response

        Returns:
            Dict mapping file paths to fixed code
        """
        fixes = {}

        # Pattern: ```filename: path/to/file.py
        pattern = r"```filename:\s*([^\n]+)\n(.*?)```"
        matches = re.findall(pattern, response, re.DOTALL)

        for file_path, code_content in matches:
            fixes[file_path.strip()] = code_content.strip()

        return fixes

    def _should_trigger_research(self, diagnosis: str, fix_response: str) -> bool:
        """
        Determine if we should trigger research agent.

        Args:
            diagnosis: Initial diagnosis
            fix_response: LLM fix response

        Returns:
            True if research is needed
        """
        # Triggers for research:
        # 1. Unknown error type
        # 2. LLM expresses uncertainty
        # 3. Complex/rare error

        uncertainty_indicators = [
            "not sure",
            "might be",
            "possibly",
            "unclear",
            "unknown",
            "requires research",
            "need more information",
        ]

        response_lower = fix_response.lower()
        diagnosis_lower = diagnosis.lower()

        for indicator in uncertainty_indicators:
            if indicator in response_lower or indicator in diagnosis_lower:
                return True

        return False

    def _format_debug_output(
        self, diagnosis: str, fixes: Dict[str, str], files_modified: List[str]
    ) -> str:
        """Format debugging output."""
        output = "Debugging Complete\n"
        output += "=" * 50 + "\n\n"

        output += "Diagnosis:\n"
        output += diagnosis + "\n\n"

        output += "=" * 50 + "\n\n"

        if files_modified:
            output += f"Fixed {len(files_modified)} file(s):\n"
            for f in files_modified:
                lines = len(fixes.get(f, "").split("\n"))
                output += f"  ✅ {f} ({lines} lines)\n"
        else:
            output += "⚠️  No files were modified\n"

        return output
