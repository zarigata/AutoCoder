from typing import Dict, Optional, Any
from autocoder.agents.base import Agent, AgentResult, AgentStatus
from autocoder.llm.orchestrator import LLMOrchestrator, TaskComplexity


class TesterAgent(Agent):
    def __init__(self, llm_orchestrator: LLMOrchestrator):
        super().__init__(
            name="Tester",
            description="creating and running tests",
            llm_orchestrator=llm_orchestrator,
            complexity=TaskComplexity.SIMPLE
        )

    def get_system_prompt(self) -> str:
        return """You are a Tester Agent, an expert in software testing and quality assurance.

Your responsibilities:
1. Write comprehensive unit tests
2. Create integration tests
3. Design edge case tests
4. Write clear test descriptions
5. Ensure good test coverage

Testing principles:
- Follow AAA pattern (Arrange, Act, Assert)
- Test one thing per test
- Use descriptive test names
- Include positive and negative test cases
- Test edge cases and boundary conditions
- Mock external dependencies
- Write maintainable tests

For Python: Use pytest
For JavaScript/TypeScript: Use Jest or Vitest
For other languages: Use appropriate testing framework

Output format:
Provide complete test code with clear test names and descriptions."""

    async def execute(self, task: str, context: Optional[Dict[str, Any]] = None) -> AgentResult:
        self.set_status(AgentStatus.RUNNING)

        if not await self.validate_input(task, context):
            self.set_status(AgentStatus.FAILED)
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error="Invalid task input"
            )

        try:
            context_info = ""
            if context:
                if "code" in context:
                    context_info += f"\n\nCode to test:\n```\n{context['code']}\n```"
                if "language" in context:
                    context_info += f"\nLanguage: {context['language']}"
                if "framework" in context:
                    context_info += f"\nTesting framework: {context['framework']}"

            user_message = f"""Task: {task}{context_info}

Please write comprehensive tests for this code. Include unit tests, edge cases, and error scenarios."""

            response = await self._generate_response(
                system_prompt=self.get_system_prompt(),
                user_message=user_message,
                temperature=0.3,
                max_tokens=3000
            )

            test_blocks = self._extract_code_blocks(response)

            self.set_status(AgentStatus.SUCCESS)
            return AgentResult(
                status=AgentStatus.SUCCESS,
                output={
                    "tests": response,
                    "test_blocks": test_blocks
                },
                metadata={
                    "num_tests": self._count_tests(response),
                    "has_edge_cases": "edge" in response.lower()
                }
            )

        except Exception as e:
            self.logger.error(f"Error executing tester: {e}")
            self.set_status(AgentStatus.FAILED)
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error=str(e)
            )

    def _extract_code_blocks(self, response: str) -> list:
        code_blocks = []
        lines = response.split("\n")
        in_code_block = False
        current_block = []
        current_language = None

        for line in lines:
            if line.strip().startswith("```"):
                if in_code_block:
                    code_blocks.append({
                        "language": current_language,
                        "code": "\n".join(current_block)
                    })
                    current_block = []
                    current_language = None
                    in_code_block = False
                else:
                    in_code_block = True
                    lang = line.strip()[3:].strip()
                    current_language = lang if lang else "text"
            elif in_code_block:
                current_block.append(line)

        return code_blocks

    def _count_tests(self, response: str) -> int:
        count = 0
        for line in response.split("\n"):
            if line.strip().startswith("def test_") or line.strip().startswith("test(") or line.strip().startswith("it("):
                count += 1
        return count
