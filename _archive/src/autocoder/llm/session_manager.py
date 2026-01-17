"""
Multi-session orchestration system for parallel LLM execution.
Allows a master LLM to coordinate multiple worker sessions across different providers.
"""

import asyncio
import uuid
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import logging

from .base import LLMProvider, Message, LLMResponse
from .orchestrator import LLMOrchestrator

logger = logging.getLogger(__name__)


class SessionStatus(Enum):
    IDLE = "idle"
    PLANNING = "planning"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class WorkerSession:
    """Represents a single LLM worker session."""
    session_id: str
    provider: str
    model: str
    status: SessionStatus = SessionStatus.IDLE
    task: Optional[str] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    tokens_used: int = 0
    cost: float = 0.0
    
    def to_dict(self) -> Dict:
        return {
            "session_id": self.session_id,
            "provider": self.provider,
            "model": self.model,
            "status": self.status.value,
            "task": self.task,
            "result": self.result,
            "error": self.error,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "tokens_used": self.tokens_used,
            "cost": self.cost
        }


class SessionManager:
    """
    Manages multiple LLM sessions with a master coordinator.
    The master LLM decides task distribution across worker sessions.
    """
    
    def __init__(self, orchestrator: LLMOrchestrator, max_parallel_sessions: int = 5):
        self.orchestrator = orchestrator
        self.max_parallel_sessions = max_parallel_sessions
        self.sessions: Dict[str, WorkerSession] = {}
        self.master_session_id: Optional[str] = None
        
    async def create_session(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None
    ) -> str:
        """Create a new worker session."""
        session_id = str(uuid.uuid4())
        
        # Auto-select provider if not specified
        if not provider:
            provider = "auto"
        
        session = WorkerSession(
            session_id=session_id,
            provider=provider,
            model=model or "auto"
        )
        
        self.sessions[session_id] = session
        logger.info(f"Created session {session_id} with provider {provider}")
        
        return session_id
    
    async def execute_with_master_coordination(
        self,
        task: str,
        context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Execute a task using master LLM coordination.
        Master LLM breaks down the task and delegates to worker sessions.
        """
        logger.info(f"Starting master coordination for task: {task[:100]}...")
        
        # Create master session
        master_id = await self.create_session(provider="claude", model="claude-3-5-sonnet-20240620")
        self.master_session_id = master_id
        self.sessions[master_id].status = SessionStatus.PLANNING
        self.sessions[master_id].started_at = datetime.now()
        
        try:
            # Step 1: Master LLM creates execution plan
            plan = await self._create_execution_plan(master_id, task, context)
            
            # Step 2: Create worker sessions based on plan
            worker_sessions = await self._create_worker_sessions(plan)
            
            # Step 3: Execute tasks in parallel across workers
            results = await self._execute_parallel_sessions(worker_sessions, plan)
            
            # Step 4: Master LLM synthesizes results
            final_result = await self._synthesize_results(master_id, results, task)
            
            self.sessions[master_id].status = SessionStatus.COMPLETED
            self.sessions[master_id].completed_at = datetime.now()
            self.sessions[master_id].result = final_result
            
            return {
                "status": "success",
                "master_session": master_id,
                "worker_sessions": [s.session_id for s in worker_sessions],
                "plan": plan,
                "results": results,
                "final_result": final_result,
                "sessions_info": {sid: s.to_dict() for sid, s in self.sessions.items()}
            }
            
        except Exception as e:
            logger.error(f"Master coordination failed: {e}")
            self.sessions[master_id].status = SessionStatus.FAILED
            self.sessions[master_id].error = str(e)
            raise
    
    async def _create_execution_plan(
        self,
        master_id: str,
        task: str,
        context: Optional[Dict]
    ) -> Dict:
        """Master LLM creates a detailed execution plan."""
        
        planning_prompt = f"""You are a Master AI Orchestrator. Your job is to break down complex coding tasks into parallel subtasks.

TASK: {task}

CONTEXT: {context or 'None'}

AVAILABLE PROVIDERS:
- Ollama (local, fast, free, good for simple tasks)
- Claude (high quality, expensive, best for complex logic)
- Gemini (balanced, good for research and documentation)
- OpenAI (versatile, good for code generation)

Create an execution plan with these requirements:
1. Break the task into 2-5 independent subtasks that can run in parallel
2. Assign each subtask to the most appropriate provider
3. Specify dependencies between subtasks if any
4. Estimate complexity (low/medium/high) for each subtask

Return a JSON plan with this structure:
{{
    "strategy": "description of overall strategy",
    "subtasks": [
        {{
            "id": "task_1",
            "description": "what to do",
            "provider": "ollama|claude|gemini|openai",
            "complexity": "low|medium|high",
            "dependencies": ["task_id"],
            "estimated_time": "seconds"
        }}
    ],
    "synthesis_strategy": "how to combine results"
}}

Be strategic: use cheap local models for simple tasks, expensive models for complex ones."""

        messages = [Message(role="user", content=planning_prompt)]
        
        response = await self.orchestrator.generate(
            messages=messages,
            provider="claude",
            model="claude-3-5-sonnet-20240620",
            temperature=0.3
        )
        
        # Parse JSON from response
        import json
        try:
            plan = json.loads(response.content)
        except json.JSONDecodeError:
            # Extract JSON from markdown code blocks if present
            import re
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response.content, re.DOTALL)
            if json_match:
                plan = json.loads(json_match.group(1))
            else:
                raise ValueError("Master LLM did not return valid JSON plan")
        
        logger.info(f"Master created plan with {len(plan.get('subtasks', []))} subtasks")
        return plan
    
    async def _create_worker_sessions(self, plan: Dict) -> List[WorkerSession]:
        """Create worker sessions based on execution plan."""
        workers = []
        
        for subtask in plan.get("subtasks", []):
            session_id = await self.create_session(
                provider=subtask.get("provider", "auto"),
                model=subtask.get("model")
            )
            
            session = self.sessions[session_id]
            session.task = subtask.get("description")
            workers.append(session)
        
        logger.info(f"Created {len(workers)} worker sessions")
        return workers
    
    async def _execute_parallel_sessions(
        self,
        workers: List[WorkerSession],
        plan: Dict
    ) -> Dict[str, Any]:
        """Execute all worker sessions in parallel."""
        
        async def execute_worker(worker: WorkerSession, subtask: Dict):
            worker.status = SessionStatus.EXECUTING
            worker.started_at = datetime.now()
            
            try:
                messages = [Message(
                    role="user",
                    content=f"{subtask['description']}\n\nProvide complete, production-ready code."
                )]
                
                response = await self.orchestrator.generate(
                    messages=messages,
                    provider=worker.provider if worker.provider != "auto" else None,
                    model=worker.model if worker.model != "auto" else None,
                    temperature=0.7
                )
                
                worker.result = response.content
                worker.tokens_used = response.usage.get("total_tokens", 0) if response.usage else 0
                worker.status = SessionStatus.COMPLETED
                worker.completed_at = datetime.now()
                
                logger.info(f"Worker {worker.session_id} completed successfully")
                
                return {
                    "task_id": subtask["id"],
                    "result": response.content,
                    "session_id": worker.session_id,
                    "provider": worker.provider,
                    "tokens": worker.tokens_used
                }
                
            except Exception as e:
                logger.error(f"Worker {worker.session_id} failed: {e}")
                worker.status = SessionStatus.FAILED
                worker.error = str(e)
                worker.completed_at = datetime.now()
                
                return {
                    "task_id": subtask["id"],
                    "error": str(e),
                    "session_id": worker.session_id
                }
        
        # Execute all workers in parallel
        tasks = [
            execute_worker(worker, subtask)
            for worker, subtask in zip(workers, plan.get("subtasks", []))
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        return {
            "subtask_results": results,
            "total_workers": len(workers),
            "successful": sum(1 for r in results if isinstance(r, dict) and "result" in r),
            "failed": sum(1 for r in results if isinstance(r, dict) and "error" in r)
        }
    
    async def _synthesize_results(
        self,
        master_id: str,
        results: Dict,
        original_task: str
    ) -> str:
        """Master LLM synthesizes worker results into final output."""
        
        synthesis_prompt = f"""You are a Master AI Orchestrator synthesizing results from parallel worker sessions.

ORIGINAL TASK: {original_task}

WORKER RESULTS:
{self._format_results_for_synthesis(results)}

Your job:
1. Combine all worker outputs into a cohesive, complete solution
2. Resolve any conflicts or inconsistencies
3. Ensure the final code is production-ready
4. Add necessary imports, error handling, and documentation
5. Provide a brief summary of what was accomplished

Return the final synthesized code and explanation."""

        messages = [Message(role="user", content=synthesis_prompt)]
        
        response = await self.orchestrator.generate(
            messages=messages,
            provider="claude",
            model="claude-3-5-sonnet-20240620",
            temperature=0.3
        )
        
        return response.content
    
    def _format_results_for_synthesis(self, results: Dict) -> str:
        """Format worker results for master synthesis."""
        formatted = []
        
        for i, result in enumerate(results.get("subtask_results", []), 1):
            if isinstance(result, dict):
                if "result" in result:
                    formatted.append(f"Worker {i} ({result.get('provider', 'unknown')}):\n{result['result']}\n")
                elif "error" in result:
                    formatted.append(f"Worker {i} FAILED: {result['error']}\n")
        
        return "\n".join(formatted)
    
    async def get_session_status(self, session_id: str) -> Optional[Dict]:
        """Get status of a specific session."""
        session = self.sessions.get(session_id)
        return session.to_dict() if session else None
    
    async def get_all_sessions(self) -> List[Dict]:
        """Get status of all sessions."""
        return [s.to_dict() for s in self.sessions.values()]
    
    async def cancel_session(self, session_id: str):
        """Cancel a running session."""
        if session_id in self.sessions:
            self.sessions[session_id].status = SessionStatus.CANCELLED
            self.sessions[session_id].completed_at = datetime.now()
            logger.info(f"Cancelled session {session_id}")
    
    async def cleanup_completed_sessions(self, keep_recent: int = 10):
        """Clean up old completed sessions."""
        completed = [
            (sid, s) for sid, s in self.sessions.items()
            if s.status in [SessionStatus.COMPLETED, SessionStatus.FAILED, SessionStatus.CANCELLED]
        ]
        
        # Sort by completion time
        completed.sort(key=lambda x: x[1].completed_at or datetime.min, reverse=True)
        
        # Remove old sessions
        for sid, _ in completed[keep_recent:]:
            del self.sessions[sid]
            logger.info(f"Cleaned up session {sid}")
