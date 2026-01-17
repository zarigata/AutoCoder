import asyncio
from typing import Dict, List, Optional, Any
from enum import Enum
import structlog

from autocoder.agents.base import Agent, AgentResult, AgentStatus
from autocoder.agents.planner import PlannerAgent
from autocoder.agents.coder import CoderAgent
from autocoder.agents.tester import TesterAgent
from autocoder.agents.debugger import DebuggerAgent
from autocoder.agents.researcher import ResearcherAgent
from autocoder.llm.orchestrator import LLMOrchestrator
from autocoder.core.config import settings

logger = structlog.get_logger()


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"


class Task:
    def __init__(
        self,
        id: str,
        description: str,
        agent_type: str,
        dependencies: Optional[List[str]] = None,
        context: Optional[Dict[str, Any]] = None
    ):
        self.id = id
        self.description = description
        self.agent_type = agent_type
        self.dependencies = dependencies or []
        self.context = context or {}
        self.status = TaskStatus.PENDING
        self.result: Optional[AgentResult] = None
        self.error: Optional[str] = None


class AgentOrchestrator:
    def __init__(self, llm_orchestrator: LLMOrchestrator):
        self.llm = llm_orchestrator
        self.agents: Dict[str, Agent] = {}
        self.tasks: Dict[str, Task] = {}
        self.execution_history: List[Dict[str, Any]] = []
        self._initialize_agents()

    def _initialize_agents(self) -> None:
        self.agents["planner"] = PlannerAgent(self.llm)
        self.agents["coder"] = CoderAgent(self.llm)
        self.agents["tester"] = TesterAgent(self.llm)
        self.agents["debugger"] = DebuggerAgent(self.llm)
        self.agents["researcher"] = ResearcherAgent(self.llm)
        
        logger.info(f"Initialized {len(self.agents)} agents")

    async def execute_task(
        self,
        description: str,
        context: Optional[Dict[str, Any]] = None,
        auto_plan: bool = True
    ) -> Dict[str, Any]:
        logger.info("Starting task execution", description=description)

        if auto_plan:
            plan_result = await self._create_plan(description, context)
            
            if plan_result.status != AgentStatus.SUCCESS:
                return {
                    "status": "failed",
                    "error": "Failed to create execution plan",
                    "details": plan_result.error
                }

            plan = plan_result.output
            tasks = self._create_tasks_from_plan(plan)
        else:
            tasks = [Task(
                id="task_1",
                description=description,
                agent_type="coder",
                context=context
            )]

        self.tasks = {task.id: task for task in tasks}

        results = await self._execute_tasks()

        return {
            "status": "completed" if all(r["status"] == "completed" for r in results.values()) else "partial",
            "results": results,
            "execution_history": self.execution_history
        }

    async def _create_plan(
        self,
        description: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResult:
        planner = self.agents["planner"]
        return await planner.execute(description, context)

    def _create_tasks_from_plan(self, plan: Dict[str, Any]) -> List[Task]:
        tasks = []
        
        for step in plan.get("steps", []):
            task = Task(
                id=f"task_{step['id']}",
                description=step["description"],
                agent_type=step.get("agent", "coder").lower(),
                dependencies=[f"task_{dep}" for dep in step.get("dependencies", [])],
                context={
                    "complexity": step.get("complexity", "medium"),
                    "estimated_time": step.get("estimated_time_minutes", 10)
                }
            )
            tasks.append(task)

        return tasks

    async def _execute_tasks(self) -> Dict[str, Any]:
        results = {}
        max_iterations = settings.agent_max_iterations
        iteration = 0

        while iteration < max_iterations:
            iteration += 1
            
            ready_tasks = self._get_ready_tasks()
            
            if not ready_tasks:
                break

            if settings.agent_parallel_execution:
                task_results = await self._execute_parallel(ready_tasks)
            else:
                task_results = await self._execute_sequential(ready_tasks)

            for task_id, result in task_results.items():
                results[task_id] = result

        for task_id, task in self.tasks.items():
            if task_id not in results:
                results[task_id] = {
                    "status": "failed",
                    "error": "Task not executed within iteration limit"
                }

        return results

    def _get_ready_tasks(self) -> List[Task]:
        ready = []
        
        for task in self.tasks.values():
            if task.status != TaskStatus.PENDING:
                continue

            dependencies_met = all(
                self.tasks[dep_id].status == TaskStatus.COMPLETED
                for dep_id in task.dependencies
                if dep_id in self.tasks
            )

            if dependencies_met:
                ready.append(task)

        return ready

    async def _execute_parallel(self, tasks: List[Task]) -> Dict[str, Any]:
        max_parallel = min(len(tasks), settings.agent_max_parallel)
        tasks_to_execute = tasks[:max_parallel]

        logger.info(f"Executing {len(tasks_to_execute)} tasks in parallel")

        coroutines = [
            self._execute_single_task(task)
            for task in tasks_to_execute
        ]

        results = await asyncio.gather(*coroutines, return_exceptions=True)

        task_results = {}
        for task, result in zip(tasks_to_execute, results):
            if isinstance(result, Exception):
                task_results[task.id] = {
                    "status": "failed",
                    "error": str(result)
                }
            else:
                task_results[task.id] = result

        return task_results

    async def _execute_sequential(self, tasks: List[Task]) -> Dict[str, Any]:
        logger.info(f"Executing {len(tasks)} tasks sequentially")

        task_results = {}
        for task in tasks:
            result = await self._execute_single_task(task)
            task_results[task.id] = result

        return task_results

    async def _execute_single_task(self, task: Task) -> Dict[str, Any]:
        logger.info(f"Executing task: {task.id}", agent=task.agent_type)

        task.status = TaskStatus.RUNNING

        try:
            agent = self.agents.get(task.agent_type)
            
            if not agent:
                logger.warning(f"Agent {task.agent_type} not found, using coder")
                agent = self.agents["coder"]

            result = await agent.execute(task.description, task.context)

            if result.status == AgentStatus.SUCCESS:
                task.status = TaskStatus.COMPLETED
                task.result = result
            else:
                task.status = TaskStatus.FAILED
                task.error = result.error

            self.execution_history.append({
                "task_id": task.id,
                "agent": task.agent_type,
                "status": task.status.value,
                "result": result.output if result.status == AgentStatus.SUCCESS else None,
                "error": result.error
            })

            return {
                "status": "completed" if result.status == AgentStatus.SUCCESS else "failed",
                "output": result.output,
                "error": result.error,
                "metadata": result.metadata
            }

        except Exception as e:
            logger.error(f"Error executing task {task.id}: {e}")
            task.status = TaskStatus.FAILED
            task.error = str(e)

            return {
                "status": "failed",
                "error": str(e)
            }

    async def get_agent_status(self) -> Dict[str, Any]:
        return {
            "agents": {
                name: {
                    "name": agent.name,
                    "description": agent.description,
                    "status": agent.status.value
                }
                for name, agent in self.agents.items()
            },
            "tasks": {
                task_id: {
                    "description": task.description,
                    "status": task.status.value,
                    "agent": task.agent_type
                }
                for task_id, task in self.tasks.items()
            }
        }

    def add_custom_agent(self, name: str, agent: Agent) -> None:
        self.agents[name] = agent
        logger.info(f"Added custom agent: {name}")
