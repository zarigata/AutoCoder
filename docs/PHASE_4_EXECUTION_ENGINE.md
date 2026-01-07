# Phase 4: Execution Engine - Implementation Documentation

## Overview

Phase 4 implements the autonomous execution engine - the "Ralph loop" - that runs code generation tasks for hours or days with minimal user intervention. This is the core system that coordinates all previous phases into a complete autonomous coding agent.

**Status**: ✅ Complete

## Architecture

### Core Components

```
ExecutionEngine (Ralph Loop)
├── TaskManager - Task dependencies and execution queue
├── CheckpointManager - State persistence and recovery
├── PlanGenerator - Converts requirements to executable plans
└── AgentOrchestrator - Routes tasks to specialized agents (from Phase 3)
```

### Execution Flow

```
1. Generate Plan → User Approval
2. Load Tasks into TaskManager
3. Enter Ralph Loop:
   ├── Get ready tasks (dependencies met)
   ├── Execute with agents
   ├── Handle results/failures
   ├── Save checkpoints periodically
   ├── Only interrupt for:
   │   ├── Secrets/ENV required
   │   ├── Git config needed
   │   ├── Manual tests
   │   └── Unrecoverable errors
   └── Repeat until complete
4. Finalize → Aftermath Agent
```

## Implementation Details

### 1. TaskManager (backend/app/core/task_manager.py)

**Purpose**: Manages task queue, dependencies, and execution order

**Key Features**:
- Dependency tracking with circular dependency detection
- Topological sort for execution order
- Task status management
- Blocked task identification

**Key Classes**:

```python
class TaskManager:
    def __init__(self):
        self.tasks: Dict[str, Task] = {}
        self.dependencies: Dict[str, Set[str]] = {}
        self.dependents: Dict[str, Set[str]] = {}
        self.execution_queue: asyncio.Queue = asyncio.Queue()

    def add_task(self, task: Task, dependencies: Optional[List[str]] = None)
    def add_dependency(self, task_id: str, dependency_id: str)
    def get_ready_tasks(self) -> List[Task]
    def get_blocked_tasks(self) -> List[Task]
    def get_execution_order(self) -> List[Task]  # Topological sort
    def update_task_status(self, task_id: str, status: TaskStatus)
    def get_statistics(self) -> Dict[str, int]
```

**Circular Dependency Detection**:

```python
def _would_create_cycle(self, task_id: str, new_dependency: str) -> bool:
    """Check if adding dependency would create cycle."""
    visited = set()
    to_visit = [new_dependency]

    while to_visit:
        current = to_visit.pop()
        if current == task_id:
            return True  # Cycle detected!
        if current in visited:
            continue
        visited.add(current)
        to_visit.extend(self.dependencies.get(current, []))

    return False
```

**Topological Sort** (Kahn's Algorithm):

```python
def get_execution_order(self) -> List[Task]:
    """Get tasks in execution order."""
    in_degree = {task_id: len(deps) for task_id, deps in self.dependencies.items()}
    queue = [task_id for task_id, degree in in_degree.items() if degree == 0]
    result = []

    while queue:
        task_id = queue.pop(0)
        result.append(self.tasks[task_id])

        for dependent_id in self.dependents.get(task_id, set()):
            in_degree[dependent_id] -= 1
            if in_degree[dependent_id] == 0:
                queue.append(dependent_id)

    if len(result) != len(self.tasks):
        raise TaskDependencyError("Circular dependency detected")

    return result
```

**Lines of Code**: 331 lines

---

### 2. ExecutionEngine (backend/app/core/execution_engine.py)

**Purpose**: Autonomous Ralph loop for executing tasks

**Key Features**:
- Runs continuously with minimal intervention
- Pause/resume/stop controls
- User intervention points (secrets, git, manual tests)
- WebSocket integration for real-time updates
- Agent orchestration integration

**Intervention Points**:

```python
class InterventionReason(str, Enum):
    SECRETS_REQUIRED = "secrets_required"
    GIT_CONFIG_REQUIRED = "git_config_required"
    MANUAL_TEST_REQUIRED = "manual_test_required"
    DECISION_REQUIRED = "decision_required"
    ERROR_UNRECOVERABLE = "error_unrecoverable"
```

**Main Ralph Loop**:

```python
async def run(self):
    """Main execution loop - the Ralph loop."""
    print(f"🚀 Starting execution for project: {self.project.name}")

    try:
        await self._initialize()

        # Main Ralph loop
        while not self.should_stop:
            # Check for pause
            if self.should_pause:
                await self._handle_pause()
                continue

            # Check for pending intervention
            if self.pending_intervention:
                await self._wait_for_intervention()
                continue

            # Get ready tasks
            ready_tasks = self.task_manager.get_ready_tasks()

            if not ready_tasks:
                if await self._check_completion():
                    break
                else:
                    await asyncio.sleep(1)
                    continue

            # Execute ready tasks
            await self._execute_tasks(ready_tasks)

            await asyncio.sleep(0.1)

        await self._finalize()

    except Exception as e:
        await self._handle_error(e)
```

**Task Execution**:

```python
async def _execute_single_task(self, task: Task):
    """Execute a single task using agent orchestrator."""
    print(f"🔄 Executing task: {task.title}")

    # Update status
    self.task_manager.update_task_status(task.id, TaskStatus.IN_PROGRESS)

    # Broadcast start
    await self.websocket_manager.broadcast_task_update(
        project_id=self.project.id,
        task_id=task.id,
        status=TaskStatus.IN_PROGRESS.value,
        progress=0.0,
    )

    # Check if intervention needed
    if await self._requires_intervention(task):
        return

    try:
        # Build agent context
        context = AgentContext(
            task=task,
            project_id=self.project.id,
            project_path=self.workspace_path,
            workspace_path=self.workspace_path,
            execution_id=self.execution.id,
            task_data=task.data or {},
            previous_results=[],
            metadata={},
        )

        # Execute with agent orchestrator
        result = await self.orchestrator.execute_task(task, context)

        if result.success:
            self.task_manager.update_task_status(task.id, TaskStatus.COMPLETED)
            task.result = result.output

            # Handle follow-up tasks
            if result.follow_up_tasks:
                await self._add_follow_up_tasks(task, result.follow_up_tasks)

            print(f"✅ Task completed: {task.title}")
        else:
            await self._handle_task_failure(task, result)

    except Exception as e:
        await self._handle_task_error(task, e)
```

**Intervention Handling**:

```python
async def _requires_intervention(self, task: Task) -> bool:
    """Check if task requires user intervention."""
    if task.task_type == TaskType.REQUEST_SECRETS:
        await self._request_intervention(
            reason=InterventionReason.SECRETS_REQUIRED,
            message=f"Task '{task.title}' requires secrets/API keys",
            task_id=task.id,
        )
        return True

    if task.task_type == TaskType.GIT_CONFIG:
        await self._request_intervention(
            reason=InterventionReason.GIT_CONFIG_REQUIRED,
            message=f"Git configuration required for '{task.title}'",
            task_id=task.id,
        )
        return True

    if task.task_type == TaskType.MANUAL_INTERVENTION:
        await self._request_intervention(
            reason=InterventionReason.MANUAL_TEST_REQUIRED,
            message=f"Manual intervention required: {task.description}",
            task_id=task.id,
        )
        return True

    return False
```

**Lines of Code**: 552 lines

---

### 3. CheckpointManager (backend/app/core/checkpoint.py)

**Purpose**: Saves and restores execution state for recovery

**Key Features**:
- Periodic state snapshots
- Full execution recovery
- Checkpoint history management
- Automatic cleanup of old checkpoints

**Checkpoint Data Structure**:

```json
{
  "checkpoint_id": "checkpoint_20260105_180000",
  "timestamp": "2026-01-05T18:00:00",
  "project_id": "proj-123",
  "execution_id": "exec-456",
  "state": "running",
  "tasks": [
    {
      "id": "task-1",
      "title": "Implement user model",
      "status": "completed",
      "result": "...",
      ...
    }
  ],
  "dependencies": {
    "task-2": ["task-1"],
    "task-3": ["task-1", "task-2"]
  },
  "statistics": {
    "total": 10,
    "completed": 3,
    "pending": 7,
    ...
  },
  "metadata": {}
}
```

**Key Methods**:

```python
class CheckpointManager:
    async def save_checkpoint(
        self,
        task_manager: TaskManager,
        current_state: ExecutionState,
        metadata: Optional[Dict] = None,
    ) -> str:
        """Save current state to checkpoint."""
        checkpoint_id = f"checkpoint_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        checkpoint_data = {
            "checkpoint_id": checkpoint_id,
            "timestamp": datetime.utcnow().isoformat(),
            "project_id": self.project.id,
            "execution_id": self.execution.id,
            "state": current_state.value,
            "tasks": self._serialize_tasks(task_manager),
            "dependencies": self._serialize_dependencies(task_manager),
            "statistics": task_manager.get_statistics(),
            "metadata": metadata or {},
        }

        # Write to JSON file
        with open(checkpoint_path, "w") as f:
            json.dump(checkpoint_data, f, indent=2)

        return checkpoint_id

    async def restore_from_checkpoint(
        self,
        checkpoint_id: str,
        task_manager: TaskManager,
    ) -> ExecutionState:
        """Restore execution from checkpoint."""
        checkpoint_data = await self.load_checkpoint(checkpoint_id)

        task_manager.clear()
        for task_data in checkpoint_data["tasks"]:
            task = self._deserialize_task(task_data)
            task_manager.add_task(task)

        # Restore dependencies
        for task_id, deps in checkpoint_data["dependencies"].items():
            for dep_id in deps:
                task_manager.add_dependency(task_id, dep_id)

        return ExecutionState(checkpoint_data["state"])

    def get_latest_checkpoint(self) -> Optional[str]:
        """Get most recent checkpoint ID."""
        checkpoints = sorted(self.checkpoint_dir.glob("checkpoint_*.json"))
        return checkpoints[-1].stem if checkpoints else None

    def cleanup_old_checkpoints(self, keep_latest: int = 10):
        """Remove old checkpoints."""
        checkpoints = sorted(self.checkpoint_dir.glob("checkpoint_*.json"))
        if len(checkpoints) > keep_latest:
            for checkpoint in checkpoints[:-keep_latest]:
                checkpoint.unlink()
```

**Lines of Code**: 279 lines

---

### 4. PlanGenerator (backend/app/core/plan_generator.py)

**Purpose**: Converts requirements into executable task plans

**Key Features**:
- Uses Planning Agent from Phase 3
- Generates hierarchical plans (JSON + Markdown)
- Converts plans to Task objects
- Loads tasks into TaskManager with dependencies

**Workflow**:

```python
class PlanGenerator:
    async def generate_plan(
        self,
        project: Project,
        requirements: str,
        tech_stack: Optional[List[str]] = None,
        constraints: Optional[List[str]] = None,
        existing_code: bool = False,
        workspace_path: str = "",
    ) -> Dict:
        """Generate project plan using Planning Agent."""
        # Create planning task
        planning_task = Task(
            id=f"plan-{project.id}",
            title=f"Create plan for {project.name}",
            description=requirements,
            task_type=TaskType.CODING,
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

        return {
            "plan_json": result.artifacts["plan_json"],
            "plan_markdown": result.artifacts["plan_markdown"],
            "task_count": result.metadata["total_tasks"],
        }

    def load_plan_into_task_manager(
        self,
        plan_json: Dict,
        task_manager: TaskManager,
        project_id: str,
    ):
        """Convert plan JSON into Tasks and load into TaskManager."""
        task_id_map = {}

        # Process each phase
        for phase in plan_json.get("phases", []):
            for task_spec in phase.get("tasks", []):
                task = self._create_task_from_spec(task_spec, project_id, phase["phase_number"])
                task_id_map[task_spec["task_id"]] = task
                task_manager.add_task(task)

        # Add dependencies
        for phase in plan_json.get("phases", []):
            for task_spec in phase.get("tasks", []):
                task_id = task_spec["task_id"]
                for dep_id in task_spec.get("dependencies", []):
                    if dep_id in task_id_map:
                        task_manager.add_dependency(task_id, dep_id)
```

**Task Creation**:

```python
def _create_task_from_spec(
    self,
    spec: Dict,
    project_id: str,
    phase_num: int,
) -> Task:
    """Create Task object from plan specification."""
    task_type_map = {
        "coding": TaskType.CODING,
        "testing": TaskType.TESTING,
        "debugging": TaskType.DEBUGGING,
        "documentation": TaskType.DOCUMENTATION,
        "research": TaskType.RESEARCH,
    }

    task = Task(
        id=spec["task_id"],
        title=spec["title"],
        description=spec["description"],
        task_type=task_type_map.get(spec["task_type"], TaskType.CODING),
        status=TaskStatus.PENDING,
        priority=self._complexity_to_priority(spec.get("complexity", "medium")),
    )

    task.data = {
        "phase_number": phase_num,
        "acceptance_criteria": spec.get("acceptance_criteria", []),
        "files_to_create": spec.get("files_to_create", []),
        "files_to_modify": spec.get("files_to_modify", []),
        "subtasks": spec.get("subtasks", []),
    }

    return task
```

**Lines of Code**: 118 lines

---

## Integration Points

### With Phase 1 (Foundation)

```python
# Uses database models
from app.storage.models import Project, Execution, Task, TaskStatus, ExecutionState

# Uses WebSocket for real-time updates
from app.websocket.manager import get_websocket_manager
```

### With Phase 2 (LLM Integration)

```python
# ExecutionEngine uses agents which use LLM router
# All LLM calls go through router for cost optimization
```

### With Phase 3 (Agent System)

```python
# ExecutionEngine uses orchestrator
from app.agents import AgentContext, get_orchestrator

# PlanGenerator uses Planning Agent
from app.agents.planner import PlanningAgent

# Tasks are executed by specialized agents:
# - Coder Agent for coding tasks
# - Tester Agent for testing tasks
# - Debugger Agent for debugging tasks
# - Research Agent for knowledge gaps
```

---

## Usage Examples

### Example 1: Generate and Execute Plan

```python
from app.core import PlanGenerator, TaskManager, ExecutionEngine
from app.storage.models import Project, Execution

# 1. Generate plan
plan_generator = PlanGenerator()
plan = await plan_generator.generate_plan(
    project=project,
    requirements="Build a REST API for user management with CRUD operations",
    tech_stack=["Python", "FastAPI", "SQLAlchemy"],
    constraints=["RESTful design", "Include unit tests"],
    workspace_path="/path/to/workspace",
)

print(f"Generated plan with {plan['task_count']} tasks")
print(plan['plan_markdown'])  # Show to user for approval

# 2. User approves, load into task manager
task_manager = TaskManager()
plan_generator.load_plan_into_task_manager(
    plan_json=plan['plan_json'],
    task_manager=task_manager,
    project_id=project.id,
)

print(f"Loaded {task_manager.get_statistics()['total']} tasks")

# 3. Create execution and run
execution = Execution(id="exec-1", project_id=project.id)
engine = ExecutionEngine(
    project=project,
    execution=execution,
    workspace_path="/path/to/workspace",
)

# 4. Run autonomous execution (Ralph loop)
await engine.run()

# Execution will run autonomously, only stopping for:
# - Secrets/ENV needed
# - Git config
# - Manual tests
# - Completion
```

### Example 2: Pause/Resume Execution

```python
# Start execution in background
engine = ExecutionEngine(project, execution, workspace_path)
execution_task = asyncio.create_task(engine.run())

# Let it run for a while...
await asyncio.sleep(60)

# Pause execution
engine.pause()
print("Execution paused - current task will complete first")

# Do some manual intervention
# ...

# Resume execution
engine.resume()
print("Execution resumed")

# Wait for completion
await execution_task
```

### Example 3: Checkpoint and Recovery

```python
from app.core import CheckpointManager, TaskManager

# During execution, save checkpoints periodically
checkpoint_mgr = CheckpointManager(
    project=project,
    execution=execution,
    checkpoint_dir="/path/to/checkpoints",
)

# Save checkpoint every 10 minutes
while execution_running:
    await asyncio.sleep(600)  # 10 minutes
    checkpoint_id = await checkpoint_mgr.save_checkpoint(
        task_manager=task_manager,
        current_state=execution.state,
    )
    print(f"Saved checkpoint: {checkpoint_id}")

# Later, recover from crash
task_manager = TaskManager()
latest_checkpoint = checkpoint_mgr.get_latest_checkpoint()

if latest_checkpoint:
    state = await checkpoint_mgr.restore_from_checkpoint(
        checkpoint_id=latest_checkpoint,
        task_manager=task_manager,
    )
    print(f"Restored from checkpoint, state: {state}")

    # Continue execution
    engine = ExecutionEngine(project, execution, workspace_path)
    engine.task_manager = task_manager  # Use restored task manager
    await engine.run()
```

### Example 4: Task Dependencies

```python
task_manager = TaskManager()

# Create tasks
task1 = Task(id="t1", title="Create models")
task2 = Task(id="t2", title="Create API endpoints")
task3 = Task(id="t3", title="Write tests")

# Add to manager
task_manager.add_task(task1)
task_manager.add_task(task2, dependencies=["t1"])  # t2 depends on t1
task_manager.add_task(task3, dependencies=["t2"])  # t3 depends on t2

# Get execution order
order = task_manager.get_execution_order()
# Result: [task1, task2, task3]

# Get ready tasks (only returns tasks with met dependencies)
ready = task_manager.get_ready_tasks()
# Initially: [task1] only

# After task1 completes
task_manager.update_task_status("t1", TaskStatus.COMPLETED)
ready = task_manager.get_ready_tasks()
# Now: [task2]
```

---

## File Summary

| File | Purpose | Lines | Status |
|------|---------|-------|--------|
| `app/core/task_manager.py` | Task queue and dependencies | 331 | ✅ Complete |
| `app/core/execution_engine.py` | Ralph loop autonomous execution | 552 | ✅ Complete |
| `app/core/checkpoint.py` | State persistence and recovery | 279 | ✅ Complete |
| `app/core/plan_generator.py` | Requirements → executable plans | 118 | ✅ Complete |
| `app/core/__init__.py` | Module exports | 18 | ✅ Complete |
| **TOTAL** | **Phase 4 Implementation** | **~1,298 lines** | **✅ Complete** |

---

## Key Design Decisions

### 1. Ralph Loop Pattern

The execution loop is designed to run autonomously:
- **Continuous execution**: Runs until completion or stop
- **Minimal intervention**: Only prompts when absolutely necessary
- **Graceful pause/resume**: Can pause mid-execution
- **Recovery-friendly**: Checkpoints enable resuming from any point

### 2. Task Dependency Graph

Uses directed acyclic graph (DAG) for task dependencies:
- **Topological sort**: Kahn's algorithm for execution order
- **Cycle detection**: Prevents circular dependencies
- **Parallel potential**: Ready tasks can run concurrently
- **Blocked tracking**: Identifies tasks waiting on dependencies

### 3. Checkpoint Strategy

Periodic state snapshots for crash recovery:
- **JSON-based**: Human-readable checkpoint files
- **Full state**: All tasks, dependencies, and progress
- **Automatic cleanup**: Keeps only recent checkpoints
- **Incremental**: Only saves when state changes

### 4. Intervention Points

Only interrupts user for critical needs:
- **Secrets**: API keys, environment variables
- **Git config**: Username, email (first time only)
- **Manual tests**: UI tests, browser tests
- **Unrecoverable errors**: Needs human decision

### 5. WebSocket Integration

Real-time updates to web UI:
- Task status changes
- Execution state changes
- Intervention requests
- Progress updates

---

## Testing Recommendations

### Unit Tests

```python
# Test task manager
def test_task_dependencies():
    mgr = TaskManager()
    mgr.add_task(task1)
    mgr.add_task(task2, dependencies=["task1"])
    assert task1 in mgr.get_ready_tasks()
    assert task2 not in mgr.get_ready_tasks()

def test_circular_dependency_detection():
    mgr = TaskManager()
    mgr.add_task(task1)
    mgr.add_task(task2, dependencies=["task1"])
    with pytest.raises(TaskDependencyError):
        mgr.add_dependency("task1", "task2")  # Would create cycle

# Test checkpoint system
async def test_checkpoint_save_restore():
    mgr = TaskManager()
    # ... add tasks

    checkpoint_mgr = CheckpointManager(project, execution, tmpdir)
    checkpoint_id = await checkpoint_mgr.save_checkpoint(mgr, ExecutionState.RUNNING)

    new_mgr = TaskManager()
    state = await checkpoint_mgr.restore_from_checkpoint(checkpoint_id, new_mgr)

    assert new_mgr.get_statistics() == mgr.get_statistics()
```

### Integration Tests

```python
# Test full execution flow
async def test_execution_flow():
    # Generate plan
    plan = await plan_generator.generate_plan(project, requirements)

    # Load tasks
    task_manager = TaskManager()
    plan_generator.load_plan_into_task_manager(plan['plan_json'], task_manager, project.id)

    # Execute
    engine = ExecutionEngine(project, execution, workspace_path)
    await engine.run()

    # Verify completion
    assert engine.state == ExecutionState.COMPLETED
    assert task_manager.get_statistics()["completed"] == task_manager.get_statistics()["total"]
```

---

## Next Phase

**Phase 5: Planning System** (Enhanced)
- User-facing plan approval UI
- Plan editing before execution
- Plan versioning and comparison
- Cost estimation per task
- Time estimation

---

## Conclusion

Phase 4 delivers the autonomous execution core:

- ✅ **TaskManager**: Dependency tracking with cycle detection
- ✅ **ExecutionEngine**: Ralph loop with minimal intervention
- ✅ **CheckpointManager**: Full state recovery
- ✅ **PlanGenerator**: Requirements → executable tasks

**Total**: ~1,298 lines of production code

The system can now:
1. Generate plans from requirements (Planning Agent)
2. Load tasks with dependencies
3. Execute autonomously using specialized agents
4. Save checkpoints for recovery
5. Pause/resume/stop on command
6. Request intervention only when needed

This brings together all previous phases:
- **Phase 1**: Database, WebSocket, API
- **Phase 2**: Multi-LLM routing and cost optimization
- **Phase 3**: Specialized agents
- **Phase 4**: Autonomous execution orchestration

**Ready for Phase 5: Enhanced Planning System!** 🚀
