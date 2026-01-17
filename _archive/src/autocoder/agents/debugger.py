from typing import Dict, Optional, Any
from autocoder.agents.base import Agent, AgentResult, AgentStatus
from autocoder.llm.orchestrator import LLMOrchestrator, TaskComplexity


class DebuggerAgent(Agent):
    def __init__(self, llm_orchestrator: LLMOrchestrator):
        super().__init__(
            name="Debugger",
            description="identifying and fixing bugs",
            llm_orchestrator=llm_orchestrator,
            complexity=TaskComplexity.MEDIUM
        )

    def get_system_prompt(self) -> str:
        return """You are a Debugger Agent, an expert at identifying and fixing bugs in code.

Your responsibilities:
1. Analyze error messages and stack traces
2. Identify root causes of bugs
3. Propose fixes with explanations
4. Consider edge cases that might cause issues
5. Suggest preventive measures

Debugging approach:
1. Understand the error message
2. Locate the problematic code
3. Identify the root cause
4. Propose a fix
5. Explain why the fix works
6. Suggest how to prevent similar issues

Output format:
{
    "analysis": "What's wrong and why",
    "root_cause": "The underlying issue",
    "fix": "The corrected code",
    "explanation": "Why this fix works",
    "prevention": "How to avoid this in the future"
}"""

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
                if "error" in context:
                    context_info += f"\n\nError:\n{context['error']}"
                if "stack_trace" in context:
                    context_info += f"\n\nStack trace:\n{context['stack_trace']}"
                if "code" in context:
                    context_info += f"\n\nProblematic code:\n```\n{context['code']}\n```"
                if "language" in context:
                    context_info += f"\nLanguage: {context['language']}"

            user_message = f"""Task: {task}{context_info}

Please analyze this bug and provide a fix with detailed explanation."""

            response = await self._generate_response(
                system_prompt=self.get_system_prompt(),
                user_message=user_message,
                temperature=0.3,
                max_tokens=2000
            )

            debug_info = self._parse_debug_response(response)

            self.set_status(AgentStatus.SUCCESS)
            return AgentResult(
                status=AgentStatus.SUCCESS,
                output=debug_info,
                metadata={
                    "has_fix": bool(debug_info.get("fix")),
                    "has_explanation": bool(debug_info.get("explanation"))
                }
            )

        except Exception as e:
            self.logger.error(f"Error executing debugger: {e}")
            self.set_status(AgentStatus.FAILED)
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error=str(e)
            )

    def _parse_debug_response(self, response: str) -> Dict[str, str]:
        import json
        
        try:
            if response.strip().startswith("{"):
                return json.loads(response)
        except json.JSONDecodeError:
            pass

        return {
            "analysis": response,
            "root_cause": "",
            "fix": "",
            "explanation": "",
            "prevention": ""
        }
