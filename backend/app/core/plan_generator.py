"""
Plan Generator - Creates detailed project plans using Planning Agent.
Converts plan JSON into executable tasks for the task manager.
"""

from typing import Dict, List, Optional
from uuid import uuid4

from app.agents import AgentContext, get_orchestrator
from app.agents.planner import PlanningAgent
from app.core.task_manager import TaskManager
from app.storage.models import Project, Task, TaskStatus, TaskType


class PlanGenerator:
    """
    Generates executable project plans.

    Workflow:
    1. Use Planning Agent to generate hierarchical plan (JSON + Markdown)
    2. Convert plan to Task objects
    3. Load tasks into TaskManager with dependencies
    4. Return for user approval
    """

    def __init__(self):
        """Initialize plan generator."""
        self.orchestrator = get_orchestrator()
        self.planning_agent = PlanningAgent()

    async def generate_plan(
        self,
        project: Project,
        requirements: str,
        tech_stack: Optional[List[str]] = None,
        constraints: Optional[List[str]] = None,
        existing_code: bool = False,
        workspace_path: str = "",
    ) -> Dict:
        """
        Generate project plan using Planning Agent.

        Args:
            project: Project to plan
            requirements: Project requirements
            tech_stack: Technology stack
            constraints: Constraints or limitations
            existing_code: Whether modifying existing codebase
            workspace_path: Project workspace path

        Returns:
            Dictionary with plan_json, plan_markdown, and task_count
        """
        print(f"📋 Generating plan for: {project.name}")

        # Create planning task
        planning_task = Task(
            id=f"plan-{project.id}",
            title=f"Create plan for {project.name}",
            description=requirements,
            task_type=TaskType.CODING,  # Planning agent handles this
            status=TaskStatus.IN_PROGRESS,
        )

        # Create context for planning agent
        context = AgentContext(
            task=planning_task,
            project_id=project.id,
            project_path=workspace_path,
            workspace_path=workspace_path,
            execution_id="planning",
            task_data={
                "tech_stack": tech_stack or [],
                "constraints": constraints or [],
                "existing_code": existing_code,
            },
            previous_results=[],
            metadata={},
        )

        # Generate plan using planning agent
        result = await self.planning_agent.execute(context)

        if not result.success:
            raise Exception(f"Plan generation failed: {result.error_message}")

        plan_json = result.artifacts.get("plan_json", {})
        plan_markdown = result.artifacts.get("plan_markdown", "")

        print(f"✅ Plan generated with {result.metadata.get('total_tasks', 0)} tasks")

        return {
            "plan_json": plan_json,
            "plan_markdown": plan_markdown,
            "task_count": result.metadata.get("total_tasks", 0),
        }

    def load_plan_into_task_manager(
        self, plan_json: Dict, task_manager: TaskManager, project_id: str
    ):
        """
        Convert plan JSON into Tasks and load into TaskManager.

        Args:
            plan_json: Plan JSON from Planning Agent
            task_manager: TaskManager to load tasks into
            project_id: Project ID
        """
        print("📥 Loading plan into task manager...")

        task_id_map = {}  # Maps plan task IDs to Task objects

        # Process each phase
        for phase in plan_json.get("phases", []):
            phase_num = phase.get("phase_number", 0)

            # Process each task in phase
            for task_spec in phase.get("tasks", []):
                # Create main task
                task_id = task_spec.get("task_id", str(uuid4()))
                task = self._create_task_from_spec(task_spec, project_id, phase_num)

                # Map for dependency resolution
                task_id_map[task_id] = task

                # Add to task manager (dependencies added later)
                task_manager.add_task(task)

                # Process subtasks
                for subtask_spec in task_spec.get("subtasks", []):
                    subtask_id = subtask_spec.get("subtask_id", str(uuid4()))
                    subtask = self._create_task_from_spec(
                        subtask_spec, project_id, phase_num, parent_id=task.id
                    )

                    task_id_map[subtask_id] = subtask

                    # Subtask depends on parent task completion
                    # Actually, subtasks should run as part of parent
                    # For now, skip subtask loading - they're embedded in main task
                    pass

        # Add dependencies
        for phase in plan_json.get("phases", []):
            for task_spec in phase.get("tasks", []):
                task_id = task_spec.get("task_id")
                task = task_id_map.get(task_id)

                if not task:
                    continue

                # Add dependencies
                for dep_id in task_spec.get("dependencies", []):
                    dep_task = task_id_map.get(dep_id)
                    if dep_task:
                        task_manager.add_dependency(task.id, dep_task.id)

        stats = task_manager.get_statistics()
        print(
            f"✅ Loaded {stats['total']} tasks into task manager"
        )

    def _create_task_from_spec(
        self,
        spec: Dict,
        project_id: str,
        phase_num: int,
        parent_id: Optional[str] = None,
    ) -> Task:
        """
        Create Task object from plan specification.

        Args:
            spec: Task specification from plan
            project_id: Project ID
            phase_num: Phase number
            parent_id: Parent task ID if this is a subtask

        Returns:
            Task object
        """
        # Map plan task types to TaskType enum
        task_type_map = {
            "coding": TaskType.CODING,
            "testing": TaskType.TESTING,
            "debugging": TaskType.DEBUGGING,
            "documentation": TaskType.DOCUMENTATION,
            "research": TaskType.RESEARCH,
        }

        task_type_str = spec.get("task_type", "coding")
        task_type = task_type_map.get(task_type_str, TaskType.CODING)

        # Create task
        task = Task(
            id=spec.get("task_id") or spec.get("subtask_id", str(uuid4())),
            title=spec.get("title", "Untitled task"),
            description=spec.get("description", ""),
            task_type=task_type,
            status=TaskStatus.PENDING,
            priority=self._complexity_to_priority(spec.get("complexity", "medium")),
        )

        # Add task data with plan details
        task.data = {
            "phase_number": phase_num,
            "parent_id": parent_id,
            "acceptance_criteria": spec.get("acceptance_criteria", []),
            "files_to_create": spec.get("files_to_create", []),
            "files_to_modify": spec.get("files_to_modify", []),
            "subtasks": spec.get("subtasks", []),
        }

        return task

    def _complexity_to_priority(self, complexity: str) -> str:
        """
        Convert complexity to priority.

        Args:
            complexity: low, medium, high

        Returns:
            Priority string
        """
        complexity_map = {
            "low": "low",
            "medium": "medium",
            "high": "high",
        }

        return complexity_map.get(complexity, "medium")
