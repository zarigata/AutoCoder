"""
Coder Agent - Generates code for tasks.
Prefers local Ollama models (deepseek-coder) for cost optimization.
"""

import os
import re
from pathlib import Path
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


class CoderAgent(BaseAgent):
    """
    Agent responsible for code generation and modification.

    Specializes in:
    - Creating new files
    - Modifying existing code
    - Implementing features
    - Following coding best practices
    - Optimizing for cost (prefers Ollama)
    """

    def __init__(self):
        """Initialize coder agent with code generation capabilities."""
        super().__init__(
            agent_type=AgentType.CODER,
            capabilities=[
                AgentCapability.CODE_GENERATION,
                AgentCapability.CODE_ANALYSIS,
                AgentCapability.DOCUMENTATION,
            ],
            preferred_llm=None,  # Let router decide (prefers Ollama)
            default_complexity=TaskComplexity.MEDIUM,
        )

    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute coding task.

        Args:
            context: Contains task description and file paths

        Returns:
            AgentResult with generated/modified code
        """
        await self.validate_context(context)

        task = context.task
        workspace_path = context.workspace_path

        # Extract task details
        files_to_create = context.task_data.get("files_to_create", [])
        files_to_modify = context.task_data.get("files_to_modify", [])
        requirements = task.description
        existing_code = context.task_data.get("existing_code", "")

        try:
            # Determine task complexity based on scope
            complexity = self._estimate_complexity(
                requirements, files_to_create, files_to_modify
            )

            # Generate code
            result = await self._generate_code(
                requirements=requirements,
                files_to_create=files_to_create,
                files_to_modify=files_to_modify,
                existing_code=existing_code,
                workspace_path=workspace_path,
                complexity=complexity,
            )

            return result

        except Exception as e:
            return self.create_result(
                success=False, output="", error_message=f"Code generation failed: {str(e)}"
            )

    def _estimate_complexity(
        self,
        requirements: str,
        files_to_create: List[str],
        files_to_modify: List[str],
    ) -> TaskComplexity:
        """
        Estimate task complexity based on scope.

        Args:
            requirements: Task requirements
            files_to_create: List of files to create
            files_to_modify: List of files to modify

        Returns:
            TaskComplexity level
        """
        total_files = len(files_to_create) + len(files_to_modify)
        requirement_length = len(requirements)

        # Simple heuristic
        if total_files > 5 or requirement_length > 1000:
            return TaskComplexity.HIGH
        elif total_files > 2 or requirement_length > 300:
            return TaskComplexity.MEDIUM
        else:
            return TaskComplexity.LOW

    async def _generate_code(
        self,
        requirements: str,
        files_to_create: List[str],
        files_to_modify: List[str],
        existing_code: str,
        workspace_path: str,
        complexity: TaskComplexity,
    ) -> AgentResult:
        """
        Generate code using LLM.

        Args:
            requirements: What to implement
            files_to_create: Files to create
            files_to_modify: Files to modify
            existing_code: Existing code context
            workspace_path: Project workspace path
            complexity: Task complexity

        Returns:
            AgentResult with code
        """
        system_prompt = self._get_coding_system_prompt()
        user_prompt = self._build_coding_prompt(
            requirements=requirements,
            files_to_create=files_to_create,
            files_to_modify=files_to_modify,
            existing_code=existing_code,
        )

        # Use LLM router - will prefer Ollama for cost optimization
        response = await self.generate_with_llm(
            prompt=user_prompt,
            system_prompt=system_prompt,
            complexity=complexity,
            task_type="code_generation",
            max_tokens=8192,
            temperature=0.3,  # Lower temperature for more deterministic code
        )

        # Parse code blocks from response
        code_blocks = self._extract_code_blocks(response.content)

        # Write files to workspace
        files_created = []
        files_modified = []

        for file_path, code_content in code_blocks.items():
            full_path = os.path.join(workspace_path, file_path)

            # Check if file exists
            if os.path.exists(full_path):
                files_modified.append(file_path)
            else:
                files_created.append(file_path)

            # Create directories if needed
            os.makedirs(os.path.dirname(full_path), exist_ok=True)

            # Write file
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(code_content)

        output_summary = self._create_output_summary(
            files_created, files_modified, code_blocks
        )

        return self.create_result(
            success=True,
            output=output_summary,
            files_created=files_created,
            files_modified=files_modified,
            artifacts={"code_blocks": code_blocks},
            llm_response=response,
            metadata={
                "provider": response.provider.value,
                "cost": response.cost,
                "tokens": response.tokens_input + response.tokens_output,
            },
        )

    def _get_coding_system_prompt(self) -> str:
        """Get system prompt for code generation."""
        return """You are an expert software engineer specializing in clean, efficient code.

Key principles:
1. Write clean, readable, well-documented code
2. Follow language best practices and conventions
3. Include error handling and edge cases
4. Write modular, reusable code
5. Add helpful comments for complex logic
6. Use type hints (Python, TypeScript, etc.)
7. Follow SOLID principles
8. Consider performance and security

Output Format:
For each file, use this format:

```filename: path/to/file.py
# File content here
def example():
    pass
```

You can include multiple files in your response.
Each code block MUST start with ```filename: and include the relative file path.

IMPORTANT:
- Use proper indentation (4 spaces for Python, 2 for JS/TS)
- Include all necessary imports
- Write complete, working code (no placeholders or TODO comments)
- Add docstrings/comments for complex functions
- Return ONLY code blocks, no explanatory text outside blocks"""

    def _build_coding_prompt(
        self,
        requirements: str,
        files_to_create: List[str],
        files_to_modify: List[str],
        existing_code: str,
    ) -> str:
        """Build prompt for code generation."""
        prompt = f"""Implement the following requirements:

REQUIREMENTS:
{requirements}

"""

        if files_to_create:
            prompt += f"""FILES TO CREATE:
{chr(10).join(f'- {f}' for f in files_to_create)}

"""

        if files_to_modify:
            prompt += f"""FILES TO MODIFY:
{chr(10).join(f'- {f}' for f in files_to_modify)}

"""

        if existing_code:
            prompt += f"""EXISTING CODE CONTEXT:
```
{existing_code}
```

"""

        prompt += """Generate complete, working code for all specified files.
Use the ```filename: path/to/file format for each file.
Ensure code is production-ready with proper error handling and documentation."""

        return prompt

    def _extract_code_blocks(self, response: str) -> Dict[str, str]:
        """
        Extract code blocks with filenames from LLM response.

        Expected format:
        ```filename: path/to/file.py
        code here
        ```

        Args:
            response: Raw LLM response

        Returns:
            Dictionary mapping file paths to code content
        """
        code_blocks = {}

        # Pattern to match: ```filename: path/to/file.ext
        pattern = r"```filename:\s*([^\n]+)\n(.*?)```"
        matches = re.findall(pattern, response, re.DOTALL)

        for file_path, code_content in matches:
            file_path = file_path.strip()
            code_content = code_content.strip()
            code_blocks[file_path] = code_content

        # Fallback: If no filename blocks found, try to extract generic code blocks
        if not code_blocks:
            code_blocks = self._extract_generic_code_blocks(response)

        return code_blocks

    def _extract_generic_code_blocks(self, response: str) -> Dict[str, str]:
        """
        Extract generic code blocks without filenames.
        Used as fallback when LLM doesn't follow filename format.

        Args:
            response: Raw LLM response

        Returns:
            Dictionary with generic filenames
        """
        code_blocks = {}
        pattern = r"```(?:\w+)?\n(.*?)```"
        matches = re.findall(pattern, response, re.DOTALL)

        for i, code_content in enumerate(matches):
            code_blocks[f"generated_code_{i}.txt"] = code_content.strip()

        return code_blocks

    def _create_output_summary(
        self,
        files_created: List[str],
        files_modified: List[str],
        code_blocks: Dict[str, str],
    ) -> str:
        """Create summary of what was generated."""
        summary = "Code generation completed successfully.\n\n"

        if files_created:
            summary += f"📄 Files Created ({len(files_created)}):\n"
            for f in files_created:
                lines = len(code_blocks.get(f, "").split("\n"))
                summary += f"  - {f} ({lines} lines)\n"
            summary += "\n"

        if files_modified:
            summary += f"✏️  Files Modified ({len(files_modified)}):\n"
            for f in files_modified:
                lines = len(code_blocks.get(f, "").split("\n"))
                summary += f"  - {f} ({lines} lines)\n"
            summary += "\n"

        total_lines = sum(len(code.split("\n")) for code in code_blocks.values())
        summary += f"Total: {len(code_blocks)} files, {total_lines} lines of code\n"

        return summary
