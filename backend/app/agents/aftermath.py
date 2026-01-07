"""
Aftermath Agent - Handles post-completion review and iteration.
Reviews completed projects and handles user feedback for improvements.
"""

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


class AftermathAgent(BaseAgent):
    """
    Agent responsible for post-completion review and iteration.

    Specializes in:
    - Reviewing completed work
    - Gathering user feedback
    - Identifying improvements
    - Generating follow-up plans
    - Analyzing project success
    """

    def __init__(self):
        """Initialize aftermath agent."""
        super().__init__(
            agent_type=AgentType.AFTERMATH,
            capabilities=[
                AgentCapability.REVIEW,
                AgentCapability.PLANNING,
                AgentCapability.CODE_ANALYSIS,
            ],
            preferred_llm=LLMProvider.CLAUDE,  # Use Claude for comprehensive review
            default_complexity=TaskComplexity.HIGH,
        )

    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute aftermath review.

        Args:
            context: Contains project completion data and user feedback

        Returns:
            AgentResult with review and recommendations
        """
        await self.validate_context(context)

        task = context.task
        workspace_path = context.workspace_path

        # Extract completion context
        project_id = context.project_id
        completion_data = context.task_data.get("completion_data", {})
        user_feedback = context.task_data.get("user_feedback", "")
        original_requirements = context.task_data.get("original_requirements", "")

        try:
            # Perform aftermath analysis
            result = await self._perform_aftermath_review(
                project_id=project_id,
                workspace_path=workspace_path,
                completion_data=completion_data,
                user_feedback=user_feedback,
                original_requirements=original_requirements,
            )

            return result

        except Exception as e:
            return self.create_result(
                success=False,
                output="",
                error_message=f"Aftermath review failed: {str(e)}",
            )

    async def _perform_aftermath_review(
        self,
        project_id: str,
        workspace_path: str,
        completion_data: Dict[str, Any],
        user_feedback: str,
        original_requirements: str,
    ) -> AgentResult:
        """
        Perform comprehensive aftermath review.

        Args:
            project_id: Project ID
            workspace_path: Project workspace
            completion_data: Data about project completion
            user_feedback: User's feedback
            original_requirements: Original project requirements

        Returns:
            AgentResult with review
        """
        # Determine review mode based on user feedback
        if user_feedback and any(
            keyword in user_feedback.lower()
            for keyword in ["fix", "change", "improve", "add", "remove", "modify"]
        ):
            # User wants changes - generate iteration plan
            review_mode = "iteration"
        elif user_feedback and any(
            keyword in user_feedback.lower()
            for keyword in ["good", "great", "perfect", "done", "complete", "satisfied"]
        ):
            # User is satisfied - generate final report
            review_mode = "completion"
        else:
            # Neutral or no feedback - general review
            review_mode = "review"

        if review_mode == "iteration":
            result = await self._generate_iteration_plan(
                user_feedback=user_feedback,
                original_requirements=original_requirements,
                completion_data=completion_data,
                workspace_path=workspace_path,
            )
        elif review_mode == "completion":
            result = await self._generate_completion_report(
                user_feedback=user_feedback,
                completion_data=completion_data,
                workspace_path=workspace_path,
            )
        else:
            result = await self._generate_review(
                completion_data=completion_data,
                workspace_path=workspace_path,
            )

        return result

    async def _generate_iteration_plan(
        self,
        user_feedback: str,
        original_requirements: str,
        completion_data: Dict[str, Any],
        workspace_path: str,
    ) -> AgentResult:
        """
        Generate plan for iterations based on user feedback.

        Args:
            user_feedback: User's change requests
            original_requirements: Original requirements
            completion_data: Completion data
            workspace_path: Project workspace

        Returns:
            AgentResult with iteration plan
        """
        system_prompt = self._get_iteration_system_prompt()
        user_prompt = self._build_iteration_prompt(
            user_feedback=user_feedback,
            original_requirements=original_requirements,
            completion_data=completion_data,
        )

        response = await self.generate_with_llm(
            prompt=user_prompt,
            system_prompt=system_prompt,
            complexity=TaskComplexity.HIGH,
            task_type="planning",
            max_tokens=4096,
            temperature=0.7,
        )

        # Extract iteration tasks from response
        iteration_tasks = self._extract_iteration_tasks(response.content)

        return self.create_result(
            success=True,
            output=response.content,
            follow_up_tasks=iteration_tasks,
            artifacts={
                "iteration_plan": response.content,
                "mode": "iteration",
                "requires_execution": True,
            },
            llm_response=response,
            metadata={
                "review_type": "iteration",
                "tasks_generated": len(iteration_tasks),
            },
        )

    async def _generate_completion_report(
        self,
        user_feedback: str,
        completion_data: Dict[str, Any],
        workspace_path: str,
    ) -> AgentResult:
        """
        Generate final completion report.

        Args:
            user_feedback: User's satisfaction feedback
            completion_data: Completion data
            workspace_path: Project workspace

        Returns:
            AgentResult with completion report
        """
        system_prompt = """You are a project completion analyst.

Generate a comprehensive project completion report including:
1. Executive summary
2. What was accomplished
3. Key metrics (files created, tests passed, etc.)
4. Challenges overcome
5. Final recommendations for maintenance

Be concise but thorough. Celebrate the success!"""

        user_prompt = f"""Generate a project completion report.

USER FEEDBACK:
{user_feedback}

COMPLETION DATA:
{self._format_completion_data(completion_data)}

Create a markdown-formatted completion report."""

        response = await self.generate_with_llm(
            prompt=user_prompt,
            system_prompt=system_prompt,
            complexity=TaskComplexity.MEDIUM,
            task_type="documentation",
            max_tokens=2048,
            temperature=0.5,
        )

        return self.create_result(
            success=True,
            output=response.content,
            artifacts={
                "completion_report": response.content,
                "mode": "completion",
                "requires_execution": False,
            },
            llm_response=response,
            metadata={"review_type": "completion"},
        )

    async def _generate_review(
        self, completion_data: Dict[str, Any], workspace_path: str
    ) -> AgentResult:
        """
        Generate general review of completed work.

        Args:
            completion_data: Completion data
            workspace_path: Project workspace

        Returns:
            AgentResult with review
        """
        system_prompt = """You are a code reviewer analyzing a completed project.

Provide:
1. Overall assessment
2. Strengths
3. Potential improvements
4. Testing coverage
5. Code quality observations
6. Suggestions for next steps

Be constructive and specific."""

        user_prompt = f"""Review this completed project:

COMPLETION DATA:
{self._format_completion_data(completion_data)}

Provide a comprehensive review."""

        response = await self.generate_with_llm(
            prompt=user_prompt,
            system_prompt=system_prompt,
            complexity=TaskComplexity.MEDIUM,
            task_type="review",
            max_tokens=2048,
            temperature=0.5,
        )

        return self.create_result(
            success=True,
            output=response.content,
            artifacts={
                "review": response.content,
                "mode": "review",
                "requires_execution": False,
            },
            llm_response=response,
            metadata={"review_type": "general_review"},
        )

    def _get_iteration_system_prompt(self) -> str:
        """Get system prompt for iteration planning."""
        return """You are an expert project manager creating iteration plans based on user feedback.

Your role:
1. Analyze user's change requests
2. Create detailed, actionable tasks
3. Prioritize changes
4. Consider impact on existing code
5. Provide clear acceptance criteria

Output Format:
Create a markdown plan with:

# Iteration Plan

## User Requests
[Summary of what user wants]

## Proposed Changes

### Task 1: [Task Title]
- **Type**: coding|testing|debugging|documentation
- **Priority**: high|medium|low
- **Description**: [What to do]
- **Files Affected**: [List of files]
- **Acceptance Criteria**:
  - [Criterion 1]
  - [Criterion 2]

[Repeat for each task]

## Estimated Impact
[Overall impact assessment]

Be specific and actionable. Each task should be clear enough to execute immediately."""

    def _build_iteration_prompt(
        self,
        user_feedback: str,
        original_requirements: str,
        completion_data: Dict[str, Any],
    ) -> str:
        """Build iteration planning prompt."""
        prompt = f"""Create an iteration plan based on user feedback.

ORIGINAL REQUIREMENTS:
{original_requirements}

WHAT WAS BUILT:
{self._format_completion_data(completion_data)}

USER FEEDBACK (change requests):
{user_feedback}

Generate a detailed iteration plan with specific tasks to address the user's feedback."""

        return prompt

    def _format_completion_data(self, completion_data: Dict[str, Any]) -> str:
        """Format completion data for prompts."""
        formatted = []

        if "total_tasks" in completion_data:
            formatted.append(f"Total Tasks: {completion_data['total_tasks']}")

        if "tasks_completed" in completion_data:
            formatted.append(f"Tasks Completed: {completion_data['tasks_completed']}")

        if "files_created" in completion_data:
            formatted.append(f"Files Created: {len(completion_data['files_created'])}")
            formatted.append(f"  - {', '.join(completion_data['files_created'][:10])}")

        if "files_modified" in completion_data:
            formatted.append(f"Files Modified: {len(completion_data['files_modified'])}")

        if "tests_passed" in completion_data:
            formatted.append(f"Tests Passed: {completion_data['tests_passed']}")

        if "tests_failed" in completion_data:
            formatted.append(f"Tests Failed: {completion_data['tests_failed']}")

        if "total_cost" in completion_data:
            formatted.append(f"Total Cost: ${completion_data['total_cost']:.4f}")

        return "\n".join(formatted)

    def _extract_iteration_tasks(self, plan_text: str) -> List[Dict[str, Any]]:
        """
        Extract tasks from iteration plan.

        Args:
            plan_text: Iteration plan text

        Returns:
            List of task dictionaries
        """
        # Simple extraction - look for task sections
        # In production, could use more sophisticated parsing
        tasks = []

        # Look for task patterns: "### Task N:"
        import re

        task_pattern = r"### Task \d+: ([^\n]+)"
        task_matches = re.findall(task_pattern, plan_text)

        for i, task_title in enumerate(task_matches):
            # Extract task type from plan text
            task_type = TaskType.CODING  # Default

            if "test" in task_title.lower():
                task_type = TaskType.TESTING
            elif "debug" in task_title.lower() or "fix" in task_title.lower():
                task_type = TaskType.DEBUGGING
            elif "document" in task_title.lower():
                task_type = TaskType.DOCUMENTATION

            tasks.append({
                "title": task_title,
                "description": f"Iteration task: {task_title}",
                "task_type": task_type,
                "priority": "medium",
            })

        return tasks
