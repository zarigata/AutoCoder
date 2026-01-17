from typing import Dict, Optional, Any, List
from autocoder.agents.base import Agent, AgentResult, AgentStatus
from autocoder.llm.orchestrator import LLMOrchestrator, TaskComplexity


class ResearcherAgent(Agent):
    def __init__(self, llm_orchestrator: LLMOrchestrator):
        super().__init__(
            name="Researcher",
            description="searching documentation and finding information",
            llm_orchestrator=llm_orchestrator,
            complexity=TaskComplexity.SIMPLE
        )

    def get_system_prompt(self) -> str:
        return """You are a Researcher Agent, an expert at finding and synthesizing information from documentation and web sources.

Your responsibilities:
1. Search for relevant documentation
2. Find code examples and best practices
3. Identify relevant libraries and tools
4. Summarize findings clearly
5. Provide actionable recommendations

Research approach:
1. Understand what information is needed
2. Identify reliable sources
3. Extract relevant information
4. Synthesize findings
5. Provide clear recommendations

Output format:
{
    "summary": "Brief summary of findings",
    "sources": ["list", "of", "sources"],
    "key_findings": ["important", "points"],
    "recommendations": ["actionable", "suggestions"],
    "code_examples": ["relevant", "examples"]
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
                if "topic" in context:
                    context_info += f"\nTopic: {context['topic']}"
                if "language" in context:
                    context_info += f"\nLanguage: {context['language']}"
                if "framework" in context:
                    context_info += f"\nFramework: {context['framework']}"

            user_message = f"""Task: {task}{context_info}

Please research this topic and provide comprehensive findings with recommendations."""

            response = await self._generate_response(
                system_prompt=self.get_system_prompt(),
                user_message=user_message,
                temperature=0.5,
                max_tokens=2000
            )

            research_data = self._parse_research_response(response)

            self.set_status(AgentStatus.SUCCESS)
            return AgentResult(
                status=AgentStatus.SUCCESS,
                output=research_data,
                metadata={
                    "num_sources": len(research_data.get("sources", [])),
                    "num_findings": len(research_data.get("key_findings", []))
                },
                next_steps=research_data.get("recommendations", [])
            )

        except Exception as e:
            self.logger.error(f"Error executing researcher: {e}")
            self.set_status(AgentStatus.FAILED)
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error=str(e)
            )

    def _parse_research_response(self, response: str) -> Dict[str, Any]:
        import json
        
        try:
            if response.strip().startswith("{"):
                return json.loads(response)
        except json.JSONDecodeError:
            pass

        return {
            "summary": response,
            "sources": [],
            "key_findings": [],
            "recommendations": [],
            "code_examples": []
        }
