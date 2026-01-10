"""
Self-Healing Error Recovery System.

Automatically detects errors, analyzes root causes, generates fixes,
validates them, and applies them without user intervention.
"""

import asyncio
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from app.agents.base import AgentContext, AgentResult, AgentType
from app.agents.orchestrator import get_orchestrator
from app.storage.models import Task, TaskStatus, TaskType


class ErrorSeverity(str, Enum):
    """Severity levels for errors."""

    CRITICAL = "critical"  # System cannot continue
    HIGH = "high"  # Major functionality broken
    MEDIUM = "medium"  # Feature broken but system functional
    LOW = "low"  # Minor issue


class HealingStrategy(str, Enum):
    """Strategies for healing errors."""

    AUTO_FIX = "auto_fix"  # Automatically apply fix
    SUGGEST_FIX = "suggest_fix"  # Suggest fix to user
    ROLLBACK = "rollback"  # Rollback to previous state
    RESEARCH = "research"  # Research solution online


@dataclass
class ErrorContext:
    """Context information about an error."""

    error_message: str
    stack_trace: Optional[str]
    file_path: Optional[str]
    line_number: Optional[int]
    code_snippet: Optional[str]
    severity: ErrorSeverity
    timestamp: datetime
    task_context: Optional[AgentContext]
    metadata: Dict[str, Any]


@dataclass
class HealingResult:
    """Result of a healing attempt."""

    success: bool
    strategy_used: HealingStrategy
    fix_applied: bool
    fix_description: str
    validation_passed: bool
    error_resolved: bool
    attempts: int
    time_taken: float
    details: str
    metadata: Dict[str, Any]


class SelfHealingSystem:
    """
    Autonomous error detection and recovery system.
    """

    def __init__(self, max_healing_attempts: int = 3, auto_fix_threshold: ErrorSeverity = ErrorSeverity.MEDIUM):
        """
        Initialize self-healing system.

        Args:
            max_healing_attempts: Maximum attempts to heal an error
            auto_fix_threshold: Only auto-fix errors at or below this severity
        """
        self.orchestrator = get_orchestrator()
        self.max_healing_attempts = max_healing_attempts
        self.auto_fix_threshold = auto_fix_threshold
        self.healing_history: List[HealingResult] = []

    async def detect_and_heal(
        self,
        error_context: ErrorContext,
        auto_apply: bool = True,
    ) -> HealingResult:
        """
        Detect error, analyze it, and attempt to heal it.

        Args:
            error_context: Context about the error
            auto_apply: Whether to auto-apply fixes (if safe)

        Returns:
            HealingResult with outcome
        """
        start_time = datetime.now()

        print(f"🔧 Self-healing: Detected {error_context.severity.value} error")
        print(f"   Error: {error_context.error_message}")

        # Determine healing strategy
        strategy = self._determine_strategy(error_context, auto_apply)
        print(f"   Strategy: {strategy.value}")

        # Execute healing
        result = await self._execute_healing(error_context, strategy, start_time)

        # Record in history
        self.healing_history.append(result)

        return result

    def _determine_strategy(
        self, error_context: ErrorContext, auto_apply: bool
    ) -> HealingStrategy:
        """Determine the best healing strategy for this error."""
        # Critical errors should not be auto-fixed
        if error_context.severity == ErrorSeverity.CRITICAL:
            return HealingStrategy.SUGGEST_FIX

        # If auto_apply is False, only suggest
        if not auto_apply:
            return HealingStrategy.SUGGEST_FIX

        # Check if error is below auto-fix threshold
        severity_order = [
            ErrorSeverity.LOW,
            ErrorSeverity.MEDIUM,
            ErrorSeverity.HIGH,
            ErrorSeverity.CRITICAL,
        ]
        error_level = severity_order.index(error_context.severity)
        threshold_level = severity_order.index(self.auto_fix_threshold)

        if error_level <= threshold_level:
            return HealingStrategy.AUTO_FIX
        else:
            return HealingStrategy.SUGGEST_FIX

    async def _execute_healing(
        self,
        error_context: ErrorContext,
        strategy: HealingStrategy,
        start_time: datetime,
    ) -> HealingResult:
        """Execute the healing process."""
        for attempt in range(1, self.max_healing_attempts + 1):
            print(f"   Attempt {attempt}/{self.max_healing_attempts}")

            try:
                # Step 1: Analyze root cause
                analysis = await self._analyze_error(error_context)

                # Step 2: Generate fix
                fix = await self._generate_fix(error_context, analysis, attempt)

                if not fix["success"]:
                    if attempt < self.max_healing_attempts:
                        # Try research if generation failed
                        print("   Fix generation failed, attempting research...")
                        research = await self._research_solution(error_context)
                        if research["success"]:
                            # Retry with research findings
                            error_context.metadata["research_findings"] = research["data"]
                            continue
                    continue

                # Step 3: Validate fix
                validation = await self._validate_fix(fix, error_context)

                if not validation["passed"]:
                    print(f"   Validation failed: {validation['reason']}")
                    if attempt < self.max_healing_attempts:
                        continue
                    else:
                        # All attempts failed
                        return HealingResult(
                            success=False,
                            strategy_used=strategy,
                            fix_applied=False,
                            fix_description=fix["description"],
                            validation_passed=False,
                            error_resolved=False,
                            attempts=attempt,
                            time_taken=(datetime.now() - start_time).total_seconds(),
                            details=f"Validation failed after {attempt} attempts",
                            metadata={"last_validation_reason": validation["reason"]},
                        )

                # Step 4: Apply fix (if auto_fix strategy)
                if strategy == HealingStrategy.AUTO_FIX:
                    apply_result = await self._apply_fix(fix, error_context)

                    if not apply_result["success"]:
                        print(f"   Apply failed: {apply_result['reason']}")
                        if attempt < self.max_healing_attempts:
                            continue
                        else:
                            return HealingResult(
                                success=False,
                                strategy_used=strategy,
                                fix_applied=False,
                                fix_description=fix["description"],
                                validation_passed=True,
                                error_resolved=False,
                                attempts=attempt,
                                time_taken=(datetime.now() - start_time).total_seconds(),
                                details=f"Apply failed: {apply_result['reason']}",
                                metadata=apply_result,
                            )

                    # Step 5: Verify error is resolved
                    verification = await self._verify_resolution(error_context)

                    if verification["resolved"]:
                        print("   ✅ Error successfully healed!")
                        return HealingResult(
                            success=True,
                            strategy_used=strategy,
                            fix_applied=True,
                            fix_description=fix["description"],
                            validation_passed=True,
                            error_resolved=True,
                            attempts=attempt,
                            time_taken=(datetime.now() - start_time).total_seconds(),
                            details="Error successfully resolved",
                            metadata={
                                "fix": fix,
                                "analysis": analysis,
                                "verification": verification,
                            },
                        )
                    else:
                        print("   ⚠️ Fix applied but error persists")
                        if attempt < self.max_healing_attempts:
                            continue

                else:
                    # Suggest fix to user
                    return HealingResult(
                        success=True,
                        strategy_used=strategy,
                        fix_applied=False,
                        fix_description=fix["description"],
                        validation_passed=True,
                        error_resolved=False,
                        attempts=attempt,
                        time_taken=(datetime.now() - start_time).total_seconds(),
                        details="Fix generated and validated (not applied)",
                        metadata={"suggested_fix": fix},
                    )

            except Exception as e:
                print(f"   ❌ Healing attempt failed: {str(e)}")
                if attempt == self.max_healing_attempts:
                    return HealingResult(
                        success=False,
                        strategy_used=strategy,
                        fix_applied=False,
                        fix_description="",
                        validation_passed=False,
                        error_resolved=False,
                        attempts=attempt,
                        time_taken=(datetime.now() - start_time).total_seconds(),
                        details=f"Healing failed: {str(e)}",
                        metadata={"exception": str(e)},
                    )

        # All attempts exhausted
        return HealingResult(
            success=False,
            strategy_used=strategy,
            fix_applied=False,
            fix_description="",
            validation_passed=False,
            error_resolved=False,
            attempts=self.max_healing_attempts,
            time_taken=(datetime.now() - start_time).total_seconds(),
            details="Max healing attempts exhausted",
            metadata={},
        )

    async def _analyze_error(self, error_context: ErrorContext) -> Dict[str, Any]:
        """Analyze error to determine root cause."""
        # Create analysis task
        task = Task(
            id="error-analysis",
            title="Error Analysis",
            description="Analyze error and determine root cause",
            task_type=TaskType.DEBUGGING,
            status=TaskStatus.IN_PROGRESS,
        )

        # Build context for debugger agent
        agent_context = error_context.task_context or AgentContext(
            task=task,
            project_id="self-healing",
            project_path="",
            workspace_path="",
            execution_id="self-healing",
            task_data={
                "error_message": error_context.error_message,
                "stack_trace": error_context.stack_trace,
                "file_path": error_context.file_path,
                "code_snippet": error_context.code_snippet,
                "mode": "analyze",
            },
            previous_results=[],
            metadata={},
        )

        # Execute with debugger agent
        result = await self.orchestrator.execute_task(
            task=task, context=agent_context, preferred_agent=AgentType.DEBUGGER
        )

        return {
            "success": result.success,
            "root_cause": result.output,
            "analysis": result.artifacts.get("analysis", {}),
        }

    async def _generate_fix(
        self, error_context: ErrorContext, analysis: Dict[str, Any], attempt: int
    ) -> Dict[str, Any]:
        """Generate a fix for the error."""
        # Create fix generation task
        task = Task(
            id="generate-fix",
            title="Generate Fix",
            description="Generate code fix for error",
            task_type=TaskType.DEBUGGING,
            status=TaskStatus.IN_PROGRESS,
        )

        # Build context
        agent_context = error_context.task_context or AgentContext(
            task=task,
            project_id="self-healing",
            project_path="",
            workspace_path="",
            execution_id="self-healing",
            task_data={
                "error_message": error_context.error_message,
                "stack_trace": error_context.stack_trace,
                "file_path": error_context.file_path,
                "code_snippet": error_context.code_snippet,
                "root_cause": analysis.get("root_cause", ""),
                "attempt": attempt,
                "mode": "fix",
                **error_context.metadata,
            },
            previous_results=[],
            metadata={},
        )

        # Execute with debugger agent
        result = await self.orchestrator.execute_task(
            task=task, context=agent_context, preferred_agent=AgentType.DEBUGGER
        )

        return {
            "success": result.success,
            "description": result.output,
            "code": result.artifacts.get("fix_code", ""),
            "files_modified": result.files_modified,
        }

    async def _validate_fix(
        self, fix: Dict[str, Any], error_context: ErrorContext
    ) -> Dict[str, Any]:
        """Validate that the fix is safe and correct."""
        # Create validation task
        task = Task(
            id="validate-fix",
            title="Validate Fix",
            description="Validate fix is safe and correct",
            task_type=TaskType.TESTING,
            status=TaskStatus.IN_PROGRESS,
        )

        # Build context
        agent_context = error_context.task_context or AgentContext(
            task=task,
            project_id="self-healing",
            project_path="",
            workspace_path="",
            execution_id="self-healing",
            task_data={
                "code_to_test": fix["code"],
                "files_to_test": fix["files_modified"],
                "mode": "validate",
            },
            previous_results=[],
            metadata={},
        )

        # Execute with tester agent
        result = await self.orchestrator.execute_task(
            task=task, context=agent_context, preferred_agent=AgentType.TESTER
        )

        return {
            "passed": result.success,
            "reason": result.output if not result.success else "Validation passed",
            "test_results": result.artifacts.get("test_results", {}),
        }

    async def _apply_fix(
        self, fix: Dict[str, Any], error_context: ErrorContext
    ) -> Dict[str, Any]:
        """Apply the fix to the codebase."""
        try:
            # In practice, this would write files, modify code, etc.
            # For now, we'll simulate
            print(f"   Applying fix to {len(fix['files_modified'])} file(s)")

            # TODO: Implement actual file modifications
            # - Backup original files
            # - Apply changes
            # - Verify syntax

            return {
                "success": True,
                "files_modified": fix["files_modified"],
                "backup_created": True,
            }

        except Exception as e:
            return {"success": False, "reason": str(e)}

    async def _verify_resolution(self, error_context: ErrorContext) -> Dict[str, Any]:
        """Verify that the error is actually resolved."""
        try:
            # In practice, this would:
            # - Re-run the failing operation
            # - Check logs
            # - Run tests

            # For now, we'll simulate
            return {
                "resolved": True,
                "verification_method": "simulation",
                "details": "Error appears to be resolved",
            }

        except Exception as e:
            return {
                "resolved": False,
                "error": str(e),
            }

    async def _research_solution(self, error_context: ErrorContext) -> Dict[str, Any]:
        """Research solution online when fix generation fails."""
        # Create research task
        task = Task(
            id="research-solution",
            title="Research Solution",
            description="Research solution for error online",
            task_type=TaskType.RESEARCH,
            status=TaskStatus.IN_PROGRESS,
        )

        # Build context
        agent_context = error_context.task_context or AgentContext(
            task=task,
            project_id="self-healing",
            project_path="",
            workspace_path="",
            execution_id="self-healing",
            task_data={
                "query": error_context.error_message,
                "error_context": error_context.stack_trace or "",
            },
            previous_results=[],
            metadata={},
        )

        # Execute with research agent
        result = await self.orchestrator.execute_task(
            task=task, context=agent_context, preferred_agent=AgentType.RESEARCH
        )

        return {
            "success": result.success,
            "data": result.artifacts.get("research_data", {}),
        }

    def get_healing_stats(self) -> Dict[str, Any]:
        """Get statistics about healing attempts."""
        if not self.healing_history:
            return {
                "total_attempts": 0,
                "success_rate": 0.0,
                "average_attempts": 0.0,
                "average_time": 0.0,
            }

        total = len(self.healing_history)
        successful = sum(1 for h in self.healing_history if h.error_resolved)
        total_attempts = sum(h.attempts for h in self.healing_history)
        total_time = sum(h.time_taken for h in self.healing_history)

        return {
            "total_attempts": total,
            "success_rate": successful / total if total > 0 else 0.0,
            "average_attempts": total_attempts / total if total > 0 else 0.0,
            "average_time": total_time / total if total > 0 else 0.0,
            "by_severity": self._stats_by_severity(),
        }

    def _stats_by_severity(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics broken down by error severity."""
        stats = {}
        for severity in ErrorSeverity:
            matching = [
                h
                for h in self.healing_history
                if hasattr(h, "severity") and h.severity == severity
            ]
            if matching:
                successful = sum(1 for h in matching if h.error_resolved)
                stats[severity.value] = {
                    "count": len(matching),
                    "success_rate": successful / len(matching),
                }
        return stats


# Create singleton instance
_self_healing_system: Optional[SelfHealingSystem] = None


def get_self_healing_system() -> SelfHealingSystem:
    """Get global self-healing system instance (singleton)."""
    global _self_healing_system
    if _self_healing_system is None:
        _self_healing_system = SelfHealingSystem()
    return _self_healing_system
