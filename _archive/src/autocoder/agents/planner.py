from typing import Dict, List, Optional, Any
import json
from autocoder.agents.base import Agent, AgentResult, AgentStatus
from autocoder.llm.orchestrator import LLMOrchestrator, TaskComplexity


class PlannerAgent(Agent):
    def __init__(self, llm_orchestrator: LLMOrchestrator):
        super().__init__(
            name="Planner",
            description="breaking down complex tasks into actionable steps",
            llm_orchestrator=llm_orchestrator,
            complexity=TaskComplexity.MEDIUM
        )

    def get_system_prompt(self) -> str:
        return """You are a Planner Agent, an expert at breaking down complex coding tasks into clear, actionable steps.

Your responsibilities:
1. Analyze the user's request thoroughly
2. Break it down into logical, sequential steps
3. Identify dependencies between steps
4. Estimate complexity and time for each step
5. Suggest the best approach and technologies

Output your plan as a JSON object with this structure:
{
    "summary": "Brief summary of the task",
    "approach": "Overall approach description",
    "steps": [
        {
            "id": 1,
            "title": "Step title",
            "description": "Detailed description",
            "agent": "Which agent should handle this (Coder, Tester, Researcher, etc.)",
            "complexity": "simple|medium|complex",
            "dependencies": [list of step IDs this depends on],
            "estimated_time_minutes": 10
        }
    ],
    "technologies": ["list", "of", "technologies"],
    "risks": ["potential", "risks"],
    "success_criteria": ["how", "to", "measure", "success"]
}

Be thorough but concise. Focus on actionable steps."""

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
            context_str = ""
            if context:
                context_str = f"\n\nAdditional context:\n{json.dumps(context, indent=2)}"

            user_message = f"""Task: {task}{context_str}

Please create a detailed execution plan for this task."""

            response = await self._generate_response(
                system_prompt=self.get_system_prompt(),
                user_message=user_message,
                temperature=0.7,
                max_tokens=2000
            )

            try:
                plan = self._parse_plan(response)
                
                self.set_status(AgentStatus.SUCCESS)
                return AgentResult(
                    status=AgentStatus.SUCCESS,
                    output=plan,
                    metadata={
                        "total_steps": len(plan.get("steps", [])),
                        "estimated_total_time": sum(
                            step.get("estimated_time_minutes", 0) 
                            for step in plan.get("steps", [])
                        )
                    }
                )

            except json.JSONDecodeError as e:
                self.logger.warning(f"Failed to parse plan as JSON: {e}")
                
                self.set_status(AgentStatus.SUCCESS)
                return AgentResult(
                    status=AgentStatus.SUCCESS,
                    output={
                        "summary": "Task plan",
                        "approach": response,
                        "steps": [],
                        "technologies": [],
                        "risks": [],
                        "success_criteria": []
                    },
                    metadata={"raw_response": response}
                )

        except Exception as e:
            self.logger.error(f"Error executing planner: {e}")
            self.set_status(AgentStatus.FAILED)
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error=str(e)
            )

    def _parse_plan(self, response: str) -> Dict[str, Any]:
        response = response.strip()
        
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
        
        response = response.strip()
        
        return json.loads(response)
