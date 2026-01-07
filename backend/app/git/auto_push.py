"""
Auto-Push - Automated git push with conflict resolution for AutoCoder.

This module handles automatic pushing to remote repositories:
- Periodic push at configured intervals
- Conflict detection and resolution strategies
- Authentication management
- Push retry logic with backoff
- Remote status monitoring

Author: AutoCoder Development Team
Version: 1.0.0
"""

import asyncio
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from git import Repo, GitCommandError, Remote

from app.git.manager import GitManager


class PushStatus(str, Enum):
    """Push operation status."""
    SUCCESS = "success"
    FAILED = "failed"
    REJECTED = "rejected"
    UP_TO_DATE = "up_to_date"
    CONFLICT = "conflict"
    AUTH_FAILED = "auth_failed"
    NO_REMOTE = "no_remote"


class ConflictStrategy(str, Enum):
    """Conflict resolution strategies."""
    ABORT = "abort"  # Abort push on conflict
    PULL_REBASE = "pull_rebase"  # Pull with rebase then push
    PULL_MERGE = "pull_merge"  # Pull with merge then push
    FORCE = "force"  # Force push (dangerous)


@dataclass
class PushConfig:
    """Configuration for auto-push."""
    enabled: bool = False
    interval_minutes: int = 30
    remote_name: str = "origin"
    branch: Optional[str] = None  # None = current branch
    conflict_strategy: ConflictStrategy = ConflictStrategy.ABORT
    retry_attempts: int = 3
    retry_delay_seconds: int = 5
    force_push: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "enabled": self.enabled,
            "interval_minutes": self.interval_minutes,
            "remote_name": self.remote_name,
            "branch": self.branch,
            "conflict_strategy": self.conflict_strategy.value,
            "retry_attempts": self.retry_attempts,
            "retry_delay_seconds": self.retry_delay_seconds,
            "force_push": self.force_push,
        }


@dataclass
class PushResult:
    """Result of a push operation."""
    status: PushStatus
    message: str
    commits_pushed: int = 0
    remote_ref: Optional[str] = None
    error: Optional[str] = None
    conflict_resolved: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "status": self.status.value,
            "message": self.message,
            "commits_pushed": self.commits_pushed,
            "remote_ref": self.remote_ref,
            "error": self.error,
            "conflict_resolved": self.conflict_resolved,
        }


class AutoPush:
    """
    Automatic push manager with conflict resolution.

    Handles automatic pushing of commits to remote repositories with:
    - Configurable push intervals
    - Conflict detection and resolution
    - Retry logic
    - Authentication handling
    """

    def __init__(self, git_manager: GitManager, config: Optional[PushConfig] = None):
        """
        Initialize AutoPush.

        Args:
            git_manager: GitManager instance
            config: Push configuration
        """
        self.git_manager = git_manager
        self.config = config or PushConfig()

        if not git_manager.is_repository():
            raise ValueError("Git repository not initialized")

        self._repo = git_manager._repo
        self._last_push: Optional[datetime] = None
        self._push_task: Optional[asyncio.Task] = None

    def get_remote(self) -> Optional[Remote]:
        """
        Get remote repository object.

        Returns:
            Remote object or None if not configured
        """
        try:
            return self._repo.remote(self.config.remote_name)
        except ValueError:
            return None

    def check_remote_status(self) -> Dict[str, Any]:
        """
        Check remote repository status.

        Returns:
            Dictionary with remote status information
        """
        remote = self.get_remote()

        if not remote:
            return {
                "configured": False,
                "reachable": False,
                "error": "Remote not configured",
            }

        try:
            # Fetch to get latest remote state
            remote.fetch()

            # Get tracking branch
            if self._repo.head.is_detached:
                return {
                    "configured": True,
                    "reachable": True,
                    "detached_head": True,
                    "error": "HEAD is detached",
                }

            tracking_branch = self._repo.active_branch.tracking_branch()

            if not tracking_branch:
                return {
                    "configured": True,
                    "reachable": True,
                    "tracking": False,
                    "error": "No tracking branch",
                }

            # Count commits ahead/behind
            ahead = list(self._repo.iter_commits(f"{tracking_branch.name}..HEAD"))
            behind = list(self._repo.iter_commits(f"HEAD..{tracking_branch.name}"))

            return {
                "configured": True,
                "reachable": True,
                "tracking": True,
                "ahead_commits": len(ahead),
                "behind_commits": len(behind),
                "remote_ref": tracking_branch.name,
                "needs_push": len(ahead) > 0,
                "needs_pull": len(behind) > 0,
            }

        except Exception as e:
            return {
                "configured": True,
                "reachable": False,
                "error": str(e),
            }

    def push(
        self,
        branch: Optional[str] = None,
        force: bool = False,
        retry: bool = True
    ) -> PushResult:
        """
        Push commits to remote repository.

        Args:
            branch: Branch to push (None = current branch)
            force: Force push
            retry: Enable retry logic

        Returns:
            PushResult with operation status
        """
        remote = self.get_remote()

        if not remote:
            return PushResult(
                status=PushStatus.NO_REMOTE,
                message="No remote repository configured",
                error="Remote not found",
            )

        # Determine branch
        if branch is None:
            if self._repo.head.is_detached:
                return PushResult(
                    status=PushStatus.FAILED,
                    message="Cannot push: HEAD is detached",
                    error="Detached HEAD",
                )
            branch = self._repo.active_branch.name

        # Check if anything to push
        remote_status = self.check_remote_status()

        if remote_status.get("ahead_commits", 0) == 0:
            return PushResult(
                status=PushStatus.UP_TO_DATE,
                message="Already up to date with remote",
                commits_pushed=0,
            )

        # Attempt push with retry
        attempts = self.config.retry_attempts if retry else 1

        for attempt in range(attempts):
            try:
                # Perform push
                push_info = remote.push(
                    refspec=branch,
                    force=force or self.config.force_push
                )

                # Check push result
                if push_info and len(push_info) > 0:
                    info = push_info[0]

                    # Success
                    if info.flags & info.ERROR == 0:
                        return PushResult(
                            status=PushStatus.SUCCESS,
                            message=f"Successfully pushed to {remote.name}/{branch}",
                            commits_pushed=remote_status.get("ahead_commits", 0),
                            remote_ref=f"{remote.name}/{branch}",
                        )

                    # Rejected (usually due to non-fast-forward)
                    if info.flags & info.REJECTED:
                        # Try conflict resolution if configured
                        if self.config.conflict_strategy != ConflictStrategy.ABORT:
                            resolution_result = self._resolve_conflict(remote, branch)
                            if resolution_result.status == PushStatus.SUCCESS:
                                return resolution_result

                        return PushResult(
                            status=PushStatus.REJECTED,
                            message="Push rejected by remote (non-fast-forward)",
                            error=info.summary,
                        )

                return PushResult(
                    status=PushStatus.FAILED,
                    message="Push failed",
                    error="Unknown push error",
                )

            except GitCommandError as e:
                # Check for authentication error
                if "authentication" in str(e).lower() or "Permission denied" in str(e):
                    return PushResult(
                        status=PushStatus.AUTH_FAILED,
                        message="Authentication failed",
                        error=str(e),
                    )

                # Last attempt failed
                if attempt == attempts - 1:
                    return PushResult(
                        status=PushStatus.FAILED,
                        message=f"Push failed after {attempts} attempts",
                        error=str(e),
                    )

                # Wait before retry
                if retry and attempt < attempts - 1:
                    import time
                    time.sleep(self.config.retry_delay_seconds)

            except Exception as e:
                return PushResult(
                    status=PushStatus.FAILED,
                    message="Unexpected error during push",
                    error=str(e),
                )

        return PushResult(
            status=PushStatus.FAILED,
            message="Push failed",
            error="Max retries exceeded",
        )

    def _resolve_conflict(self, remote: Remote, branch: str) -> PushResult:
        """
        Resolve push conflicts based on configured strategy.

        Args:
            remote: Remote repository
            branch: Branch name

        Returns:
            PushResult with resolution status
        """
        strategy = self.config.conflict_strategy

        try:
            if strategy == ConflictStrategy.PULL_REBASE:
                # Pull with rebase
                remote.pull(rebase=True)

                # Retry push
                return self.push(branch=branch, retry=False)

            elif strategy == ConflictStrategy.PULL_MERGE:
                # Pull with merge
                remote.pull(rebase=False)

                # Retry push
                return self.push(branch=branch, retry=False)

            elif strategy == ConflictStrategy.FORCE:
                # Force push
                return self.push(branch=branch, force=True, retry=False)

            else:  # ABORT
                return PushResult(
                    status=PushStatus.CONFLICT,
                    message="Push conflict - strategy is ABORT",
                    error="Conflict resolution aborted",
                )

        except Exception as e:
            return PushResult(
                status=PushStatus.FAILED,
                message="Conflict resolution failed",
                error=str(e),
            )

    def should_push(self) -> bool:
        """
        Determine if push should be performed based on configuration.

        Returns:
            True if push should be performed
        """
        if not self.config.enabled:
            return False

        # Check if remote configured
        if not self.get_remote():
            return False

        # Check interval
        if self._last_push:
            elapsed = datetime.now() - self._last_push
            if elapsed < timedelta(minutes=self.config.interval_minutes):
                return False

        # Check if anything to push
        status = self.check_remote_status()
        return status.get("needs_push", False)

    def push_if_needed(self) -> Optional[PushResult]:
        """
        Push if configured interval has elapsed and commits are waiting.

        Returns:
            PushResult if push was attempted, None if not needed
        """
        if self.should_push():
            result = self.push()
            self._last_push = datetime.now()
            return result

        return None

    async def start_periodic_push(self):
        """
        Start periodic push background task.

        This runs indefinitely until stopped.
        """
        if not self.config.enabled:
            return

        while True:
            try:
                # Check and push if needed
                result = self.push_if_needed()

                if result:
                    if result.status == PushStatus.SUCCESS:
                        print(f"✅ Auto-push successful: {result.commits_pushed} commits")
                    elif result.status != PushStatus.UP_TO_DATE:
                        print(f"⚠️  Auto-push {result.status.value}: {result.message}")

            except Exception as e:
                print(f"❌ Auto-push error: {e}")

            # Wait for next check
            await asyncio.sleep(self.config.interval_minutes * 60)

    def start_background_push(self):
        """
        Start periodic push in background task.

        Returns task handle that can be cancelled.
        """
        if self._push_task and not self._push_task.done():
            return self._push_task

        self._push_task = asyncio.create_task(self.start_periodic_push())
        return self._push_task

    def stop_background_push(self):
        """Stop periodic push background task."""
        if self._push_task and not self._push_task.done():
            self._push_task.cancel()
            self._push_task = None


def create_auto_push(
    git_manager: GitManager,
    config: Optional[PushConfig] = None
) -> AutoPush:
    """
    Factory function to create AutoPush instance.

    Args:
        git_manager: GitManager instance
        config: Push configuration

    Returns:
        AutoPush instance
    """
    return AutoPush(git_manager, config)
