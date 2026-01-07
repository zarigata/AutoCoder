"""
Planning Agent - Creates detailed project plans with hierarchical tasks.
Uses LLM to generate structured plans that require user approval.
"""

import json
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


class PlanningAgent(BaseAgent):
    """
    Agent responsible for creating detailed project plans.

    Generates hierarchical task breakdowns with:
    - Main tasks and subtasks
    - Estimated complexity
    - Dependencies
    - Task types
    - Acceptance criteria
    """

    def __init__(self):
        """Initialize planning agent with high complexity (needs best LLM)."""
        super().__init__(
            agent_type=AgentType.PLANNING,
            capabilities=[AgentCapability.PLANNING, AgentCapability.CODE_ANALYSIS],
            preferred_llm=LLMProvider.CLAUDE,  # Use best LLM for planning
            default_complexity=TaskComplexity.HIGH,
        )

    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute planning task to generate project plan.

        Args:
            context: Contains project requirements and constraints

        Returns:
            AgentResult with generated plan in JSON format
        """
        await self.validate_context(context)

        task = context.task
        requirements = task.description

        # Extract additional context
        tech_stack = context.task_data.get("tech_stack", [])
        constraints = context.task_data.get("constraints", [])
        existing_code = context.task_data.get("existing_code", False)

        # Generate plan using LLM
        try:
            plan_json = await self._generate_plan(
                requirements=requirements,
                tech_stack=tech_stack,
                constraints=constraints,
                existing_code=existing_code,
                workspace_path=context.workspace_path,
            )

            # Validate plan structure
            self._validate_plan(plan_json)

            # Generate markdown version for human readability
            plan_markdown = self._generate_markdown(plan_json)

            return self.create_result(
                success=True,
                output=plan_markdown,
                artifacts={
                    "plan_json": plan_json,
                    "plan_markdown": plan_markdown,
                    "requires_approval": True,
                },
                metadata={
                    "total_tasks": self._count_tasks(plan_json),
                    "estimated_complexity": plan_json.get("estimated_complexity", "medium"),
                },
            )

        except Exception as e:
            return self.create_result(
                success=False, output="", error_message=f"Planning failed: {str(e)}"
            )

    async def _generate_plan(
        self,
        requirements: str,
        tech_stack: List[str],
        constraints: List[str],
        existing_code: bool,
        workspace_path: str,
    ) -> Dict[str, Any]:
        """
        Generate project plan using LLM.

        Args:
            requirements: Project requirements description
            tech_stack: List of technologies to use
            constraints: Any constraints or limitations
            existing_code: Whether modifying existing codebase
            workspace_path: Path to project workspace

        Returns:
            Plan as JSON dictionary
        """
        system_prompt = self._get_planning_system_prompt()
        user_prompt = self._build_planning_prompt(
            requirements, tech_stack, constraints, existing_code, workspace_path
        )

        response = await self.generate_with_llm(
            prompt=user_prompt,
            system_prompt=system_prompt,
            complexity=TaskComplexity.HIGH,
            task_type="planning",
            max_tokens=8192,
            temperature=0.7,
        )

        # Parse JSON from response
        plan_json = self._extract_json_from_response(response.content)

        return plan_json

    def _get_planning_system_prompt(self) -> str:
        """Get system prompt for planning agent."""
        return """You are an expert software architect and project planner.
Your role is to create detailed, actionable project plans.

Key principles:
1. Break down complex projects into clear, manageable tasks
2. Create hierarchical task structures (main tasks with subtasks)
3. Identify dependencies between tasks
4. Estimate complexity realistically
5. Include acceptance criteria for each task
6. Specify task types (coding, testing, debugging, etc.)
7. Plan for error handling and edge cases
8. Consider maintainability and best practices

Output Format:
Return a valid JSON object with this structure:
{
  "project_name": "Project Name",
  "overview": "Brief project description",
  "estimated_complexity": "low|medium|high",
  "tech_stack": ["technology1", "technology2"],
  "phases": [
    {
      "phase_number": 1,
      "phase_name": "Phase Name",
      "description": "What this phase accomplishes",
      "tasks": [
        {
          "task_id": "unique-id",
          "title": "Task title",
          "description": "Detailed description",
          "task_type": "coding|testing|debugging|documentation|research",
          "complexity": "low|medium|high",
          "estimated_subtasks": 0,
          "dependencies": ["other-task-id"],
          "acceptance_criteria": ["criterion1", "criterion2"],
          "subtasks": [
            {
              "subtask_id": "unique-sub-id",
              "title": "Subtask title",
              "description": "What to do",
              "task_type": "coding|testing|debugging",
              "files_to_modify": ["file/path"],
              "files_to_create": ["file/path"]
            }
          ]
        }
      ]
    }
  ]
}

IMPORTANT: Return ONLY valid JSON, no markdown formatting, no explanations."""

    def _build_planning_prompt(
        self,
        requirements: str,
        tech_stack: List[str],
        constraints: List[str],
        existing_code: bool,
        workspace_path: str,
    ) -> str:
        """Build planning prompt with all context."""
        prompt = f"""Create a detailed project plan for the following requirements:

REQUIREMENTS:
{requirements}

TECHNICAL STACK:
{', '.join(tech_stack) if tech_stack else 'Not specified - you decide'}

CONSTRAINTS:
{chr(10).join(f'- {c}' for c in constraints) if constraints else 'None'}

PROJECT TYPE:
{'Modifying existing codebase' if existing_code else 'Creating new project from scratch'}

WORKSPACE PATH:
{workspace_path}

Generate a comprehensive plan with:
1. Clear phases (e.g., Setup, Core Features, Testing, Polish)
2. Detailed tasks for each phase
3. Subtasks with specific file paths
4. Realistic complexity estimates
5. Dependencies between tasks
6. Acceptance criteria for validation

Return the plan as a valid JSON object following the specified format."""

        return prompt

    def _extract_json_from_response(self, response: str) -> Dict[str, Any]:
        """
        Extract JSON from LLM response, handling markdown code blocks.

        Args:
            response: Raw LLM response

        Returns:
            Parsed JSON dictionary
        """
        # Remove markdown code blocks if present
        content = response.strip()

        if content.startswith("```json"):
            content = content[7:]  # Remove ```json
        elif content.startswith("```"):
            content = content[3:]  # Remove ```

        if content.endswith("```"):
            content = content[:-3]  # Remove trailing ```

        content = content.strip()

        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse JSON plan: {e}\n\nContent:\n{content}")

    def _validate_plan(self, plan: Dict[str, Any]) -> None:
        """
        Validate plan structure.

        Args:
            plan: Plan dictionary to validate

        Raises:
            ValueError: If plan is invalid
        """
        required_fields = ["project_name", "overview", "phases"]

        for field in required_fields:
            if field not in plan:
                raise ValueError(f"Plan missing required field: {field}")

        if not isinstance(plan["phases"], list):
            raise ValueError("Plan phases must be a list")

        if len(plan["phases"]) == 0:
            raise ValueError("Plan must have at least one phase")

        # Validate each phase
        for i, phase in enumerate(plan["phases"]):
            if "tasks" not in phase:
                raise ValueError(f"Phase {i} missing tasks")

            if not isinstance(phase["tasks"], list):
                raise ValueError(f"Phase {i} tasks must be a list")

    def _generate_markdown(self, plan: Dict[str, Any]) -> str:
        """
        Generate human-readable markdown from plan JSON.

        Args:
            plan: Plan dictionary

        Returns:
            Markdown formatted plan
        """
        md = f"""# {plan['project_name']}

## Overview
{plan['overview']}

**Estimated Complexity:** {plan.get('estimated_complexity', 'medium')}

**Tech Stack:** {', '.join(plan.get('tech_stack', []))}

---

"""

        for phase in plan["phases"]:
            md += f"\n## Phase {phase['phase_number']}: {phase['phase_name']}\n\n"
            md += f"{phase.get('description', '')}\n\n"

            for task in phase["tasks"]:
                md += f"### Task: {task['title']}\n\n"
                md += f"**ID:** `{task['task_id']}`  \n"
                md += f"**Type:** {task['task_type']}  \n"
                md += f"**Complexity:** {task['complexity']}  \n"

                if task.get("dependencies"):
                    md += f"**Dependencies:** {', '.join(f'`{d}`' for d in task['dependencies'])}  \n"

                md += f"\n{task['description']}\n\n"

                if task.get("acceptance_criteria"):
                    md += "**Acceptance Criteria:**\n"
                    for criterion in task["acceptance_criteria"]:
                        md += f"- {criterion}\n"
                    md += "\n"

                if task.get("subtasks"):
                    md += "**Subtasks:**\n"
                    for subtask in task["subtasks"]:
                        md += f"- [{subtask['subtask_id']}] {subtask['title']}\n"
                    md += "\n"

                md += "---\n\n"

        return md

    def _count_tasks(self, plan: Dict[str, Any]) -> int:
        """Count total number of tasks in plan."""
        count = 0
        for phase in plan.get("phases", []):
            count += len(phase.get("tasks", []))
            for task in phase.get("tasks", []):
                count += len(task.get("subtasks", []))
        return count
