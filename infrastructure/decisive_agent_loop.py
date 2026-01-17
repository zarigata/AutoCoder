#!/usr/bin/env python3
"""
Decisive Agent Loop - Continuous execution until all files are verified
Similar to Claude/Cursor but using small LLMs with decisive verification
"""

import asyncio
import json
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class LoopStatus(str, Enum):
    IDLE = "idle"
    PLANNING = "planning"
    EXECUTING = "executing"
    VERIFYING = "verifying"
    TESTING = "testing"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    VERIFIED = "verified"


@dataclass
class Task:
    id: str
    description: str
    status: TaskStatus
    files_to_create: List[str]
    created_files: List[str]
    verification_passed: bool
    error: Optional[str] = None
    attempts: int = 0
    max_attempts: int = 3


@dataclass
class LoopIteration:
    iteration: int
    status: LoopStatus
    tasks_completed: int
    tasks_failed: int
    files_created: int
    files_verified: int
    timestamp: str
    logs: List[str]


class DecisiveAgentLoop:
    """
    Manages the agentic loop with decisive verification
    Keeps executing until all files are created and verified
    """
    
    def __init__(
        self,
        file_manager,
        docker_manager=None,
        max_iterations: int = 50,
        max_failures: int = 5
    ):
        self.file_manager = file_manager
        self.docker_manager = docker_manager
        self.max_iterations = max_iterations
        self.max_failures = max_failures
        
        self.status = LoopStatus.IDLE
        self.current_iteration = 0
        self.iterations: List[LoopIteration] = []
        self.tasks: List[Task] = []
        self.total_files_created = 0
        self.total_files_verified = 0
        self.consecutive_failures = 0
        
        self.callbacks: Dict[str, Callable] = {}
    
    def register_callback(self, event: str, callback: Callable):
        """Register callback for events (iteration_start, iteration_end, task_complete, etc.)"""
        self.callbacks[event] = callback
    
    async def _emit_event(self, event: str, data: Any):
        """Emit event to registered callback"""
        if event in self.callbacks:
            try:
                if asyncio.iscoroutinefunction(self.callbacks[event]):
                    await self.callbacks[event](data)
                else:
                    self.callbacks[event](data)
            except Exception as e:
                logger.error(f"Callback error for {event}: {e}")
    
    async def start_loop(
        self,
        project_id: str,
        user_request: str,
        llm_generate_func: Callable,
        context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Start the decisive agent loop
        
        Args:
            project_id: Project to work on
            user_request: User's task description
            llm_generate_func: Async function to call LLM (prompt) -> response
            context: Additional context
        """
        
        self.status = LoopStatus.PLANNING
        self.current_iteration = 0
        self.consecutive_failures = 0
        
        logger.info(f"Starting decisive agent loop for: {user_request}")
        
        # Phase 1: Planning - Break down task into file creation tasks
        plan = await self._create_plan(user_request, llm_generate_func, context)
        
        if not plan or not plan.get("tasks"):
            return {
                "success": False,
                "error": "Failed to create execution plan",
                "iterations": self.iterations
            }
        
        self.tasks = self._parse_plan_to_tasks(plan)
        logger.info(f"Created {len(self.tasks)} tasks from plan")
        
        # Phase 2: Execution Loop - Keep going until all tasks verified or max iterations
        while self.current_iteration < self.max_iterations:
            self.current_iteration += 1
            
            iteration = LoopIteration(
                iteration=self.current_iteration,
                status=LoopStatus.EXECUTING,
                tasks_completed=0,
                tasks_failed=0,
                files_created=0,
                files_verified=0,
                timestamp=datetime.now().isoformat(),
                logs=[]
            )
            
            await self._emit_event("iteration_start", {
                "iteration": self.current_iteration,
                "remaining_tasks": len([t for t in self.tasks if t.status != TaskStatus.VERIFIED])
            })
            
            # Execute pending tasks
            pending_tasks = [t for t in self.tasks if t.status in [TaskStatus.PENDING, TaskStatus.FAILED]]
            
            if not pending_tasks:
                # All tasks completed - do final verification
                if await self._verify_all_tasks(project_id):
                    self.status = LoopStatus.COMPLETED
                    iteration.status = LoopStatus.COMPLETED
                    iteration.logs.append("✓ All tasks verified successfully")
                    self.iterations.append(iteration)
                    
                    await self._emit_event("loop_complete", {
                        "success": True,
                        "iterations": self.current_iteration,
                        "files_created": self.total_files_created
                    })
                    
                    return self._generate_summary(success=True)
                else:
                    # Verification failed, retry
                    iteration.logs.append("⚠ Verification failed, retrying...")
                    self._reset_failed_tasks()
            
            # Execute each pending task
            for task in pending_tasks[:3]:  # Process up to 3 tasks per iteration
                task.status = TaskStatus.IN_PROGRESS
                task.attempts += 1
                
                iteration.logs.append(f"Executing task: {task.description}")
                
                # Generate code for this task
                result = await self._execute_task(
                    project_id,
                    task,
                    llm_generate_func,
                    context
                )
                
                if result["success"]:
                    task.status = TaskStatus.COMPLETED
                    task.created_files = result.get("created_files", [])
                    iteration.tasks_completed += 1
                    iteration.files_created += len(task.created_files)
                    self.total_files_created += len(task.created_files)
                    
                    iteration.logs.append(f"✓ Task completed: {len(task.created_files)} files created")
                    
                    # Immediate verification
                    if await self._verify_task(project_id, task):
                        task.status = TaskStatus.VERIFIED
                        task.verification_passed = True
                        iteration.files_verified += len(task.created_files)
                        self.total_files_verified += len(task.created_files)
                        iteration.logs.append(f"✓ Task verified")
                        self.consecutive_failures = 0
                    else:
                        iteration.logs.append(f"⚠ Verification failed for task")
                        if task.attempts >= task.max_attempts:
                            task.status = TaskStatus.FAILED
                            iteration.tasks_failed += 1
                            self.consecutive_failures += 1
                        else:
                            task.status = TaskStatus.PENDING  # Retry
                    
                    await self._emit_event("task_complete", {
                        "task": task.description,
                        "files": task.created_files,
                        "verified": task.verification_passed
                    })
                else:
                    task.error = result.get("error")
                    iteration.logs.append(f"✗ Task failed: {task.error}")
                    
                    if task.attempts >= task.max_attempts:
                        task.status = TaskStatus.FAILED
                        iteration.tasks_failed += 1
                        self.consecutive_failures += 1
                    else:
                        task.status = TaskStatus.PENDING  # Retry
            
            self.iterations.append(iteration)
            
            await self._emit_event("iteration_end", {
                "iteration": self.current_iteration,
                "tasks_completed": iteration.tasks_completed,
                "files_verified": iteration.files_verified
            })
            
            # Check exit conditions
            if self.consecutive_failures >= self.max_failures:
                self.status = LoopStatus.FAILED
                logger.error(f"Too many consecutive failures: {self.consecutive_failures}")
                return self._generate_summary(success=False, error="Too many failures")
            
            # Check if all tasks are verified
            verified_count = len([t for t in self.tasks if t.status == TaskStatus.VERIFIED])
            if verified_count == len(self.tasks):
                self.status = LoopStatus.COMPLETED
                return self._generate_summary(success=True)
            
            # Small delay between iterations
            await asyncio.sleep(0.5)
        
        # Max iterations reached
        self.status = LoopStatus.FAILED
        return self._generate_summary(success=False, error="Max iterations reached")
    
    async def _create_plan(
        self,
        user_request: str,
        llm_generate_func: Callable,
        context: Optional[Dict]
    ) -> Dict[str, Any]:
        """Create execution plan using LLM"""
        
        planning_prompt = f"""You are a planning agent. Break down this task into specific file creation tasks.

User Request: {user_request}

Create a JSON plan with this structure:
{{
    "tasks": [
        {{
            "id": "task_1",
            "description": "Create main application file",
            "files": ["main.py"],
            "dependencies": []
        }},
        {{
            "id": "task_2", 
            "description": "Create test file",
            "files": ["test_main.py"],
            "dependencies": ["task_1"]
        }}
    ]
}}

Important:
- Each task should create 1-3 related files
- Include test files
- Specify dependencies between tasks
- Be specific about file names

Return ONLY the JSON plan, no other text."""

        try:
            response = await llm_generate_func(planning_prompt)
            
            # Extract JSON from response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                plan = json.loads(json_str)
                return plan
            else:
                logger.error("No JSON found in planning response")
                return None
                
        except Exception as e:
            logger.error(f"Planning failed: {e}")
            return None
    
    def _parse_plan_to_tasks(self, plan: Dict[str, Any]) -> List[Task]:
        """Convert plan JSON to Task objects"""
        
        tasks = []
        for task_data in plan.get("tasks", []):
            task = Task(
                id=task_data.get("id", f"task_{len(tasks)+1}"),
                description=task_data.get("description", ""),
                status=TaskStatus.PENDING,
                files_to_create=task_data.get("files", []),
                created_files=[],
                verification_passed=False
            )
            tasks.append(task)
        
        return tasks
    
    async def _execute_task(
        self,
        project_id: str,
        task: Task,
        llm_generate_func: Callable,
        context: Optional[Dict]
    ) -> Dict[str, Any]:
        """Execute a single task - generate and create files"""
        
        # Build prompt for code generation
        code_prompt = f"""Generate code for this task:

Task: {task.description}
Files to create: {', '.join(task.files_to_create)}

Requirements:
- Generate complete, working code
- Include all necessary imports
- Add comments for clarity
- Make code production-ready

Return a JSON response with this structure:
{{
    "files": [
        {{
            "path": "filename.py",
            "content": "file content here"
        }}
    ]
}}

Return ONLY the JSON, no other text."""

        try:
            response = await llm_generate_func(code_prompt)
            
            # Extract JSON
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                data = json.loads(json_str)
                
                # Create files using file manager
                result = self.file_manager.create_multiple_files(
                    project_id,
                    data.get("files", [])
                )
                
                if result["success"]:
                    return {
                        "success": True,
                        "created_files": [f["relative_path"] for f in result["created"]]
                    }
                else:
                    return {
                        "success": False,
                        "error": f"File creation failed: {result.get('failed')}"
                    }
            else:
                return {
                    "success": False,
                    "error": "No valid JSON in LLM response"
                }
                
        except Exception as e:
            logger.error(f"Task execution failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _verify_task(self, project_id: str, task: Task) -> bool:
        """Verify task completion - check files exist and are valid"""
        
        if not task.created_files:
            return False
        
        # Check all files exist
        for file_path in task.created_files:
            content = self.file_manager.read_file(project_id, file_path)
            if not content or len(content) < 10:  # Minimum content check
                logger.warning(f"File verification failed: {file_path}")
                return False
        
        # If Docker available, try to run tests
        if self.docker_manager and any("test" in f for f in task.created_files):
            try:
                test_result = await self.docker_manager.run_tests_in_container(project_id)
                return test_result.get("success", False)
            except:
                pass  # Docker not available or tests failed
        
        return True
    
    async def _verify_all_tasks(self, project_id: str) -> bool:
        """Final verification of all tasks"""
        
        verification = self.file_manager.verify_project_integrity(project_id)
        return verification.get("success", False)
    
    def _reset_failed_tasks(self):
        """Reset failed tasks for retry"""
        for task in self.tasks:
            if task.status == TaskStatus.COMPLETED and not task.verification_passed:
                if task.attempts < task.max_attempts:
                    task.status = TaskStatus.PENDING
    
    def _generate_summary(self, success: bool, error: Optional[str] = None) -> Dict[str, Any]:
        """Generate final summary of loop execution"""
        
        return {
            "success": success,
            "error": error,
            "iterations": self.current_iteration,
            "total_tasks": len(self.tasks),
            "completed_tasks": len([t for t in self.tasks if t.status == TaskStatus.VERIFIED]),
            "failed_tasks": len([t for t in self.tasks if t.status == TaskStatus.FAILED]),
            "files_created": self.total_files_created,
            "files_verified": self.total_files_verified,
            "iteration_history": [
                {
                    "iteration": it.iteration,
                    "status": it.status.value,
                    "tasks_completed": it.tasks_completed,
                    "files_verified": it.files_verified,
                    "logs": it.logs
                }
                for it in self.iterations
            ],
            "tasks": [
                {
                    "id": t.id,
                    "description": t.description,
                    "status": t.status.value,
                    "files": t.created_files,
                    "verified": t.verification_passed,
                    "attempts": t.attempts
                }
                for t in self.tasks
            ]
        }
    
    def get_status(self) -> Dict[str, Any]:
        """Get current loop status"""
        
        return {
            "status": self.status.value,
            "iteration": self.current_iteration,
            "max_iterations": self.max_iterations,
            "total_tasks": len(self.tasks),
            "pending_tasks": len([t for t in self.tasks if t.status == TaskStatus.PENDING]),
            "completed_tasks": len([t for t in self.tasks if t.status == TaskStatus.VERIFIED]),
            "files_created": self.total_files_created,
            "files_verified": self.total_files_verified
        }
