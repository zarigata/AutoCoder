"""
Git Manager - Repository initialization and management.

This module provides git repository management functionality including:
- Repository initialization and configuration
- Status checking and branch management
- Repository health monitoring
- Configuration validation
- Cross-platform git operations

Author: AutoCoder Development Team
Version: 1.0.0
"""

import os
from pathlib import Path
from typing import Optional, Dict, List, Any
from dataclasses import dataclass
from enum import Enum

import git
from git import Repo, InvalidGitRepositoryError, GitCommandError


class GitStatus(str, Enum):
    """Git repository status states."""
    NOT_INITIALIZED = "not_initialized"
    CLEAN = "clean"
    MODIFIED = "modified"
    UNTRACKED = "untracked"
    CONFLICTS = "conflicts"
    DETACHED_HEAD = "detached_head"


@dataclass
class GitConfig:
    """Git configuration data."""
    user_name: Optional[str] = None
    user_email: Optional[str] = None
    remote_url: Optional[str] = None
    default_branch: str = "main"

    def is_valid(self) -> bool:
        """Check if basic git config is valid."""
        return bool(self.user_name and self.user_email)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "user_name": self.user_name,
            "user_email": self.user_email,
            "remote_url": self.remote_url,
            "default_branch": self.default_branch,
        }


@dataclass
class RepoStatus:
    """Repository status information."""
    status: GitStatus
    current_branch: str
    is_dirty: bool
    modified_files: List[str]
    untracked_files: List[str]
    staged_files: List[str]
    ahead_commits: int
    behind_commits: int
    has_remote: bool

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "status": self.status.value,
            "current_branch": self.current_branch,
            "is_dirty": self.is_dirty,
            "modified_files": self.modified_files,
            "untracked_files": self.untracked_files,
            "staged_files": self.staged_files,
            "ahead_commits": self.ahead_commits,
            "behind_commits": self.behind_commits,
            "has_remote": self.has_remote,
        }


class GitManager:
    """
    Git repository manager for AutoCoder projects.

    Handles all git operations including initialization, configuration,
    status checking, and repository management.
    """

    # Files that should never be committed
    IGNORED_PATTERNS = [
        ".env",
        "*.env.local",
        "*.env.production",
        "secrets.json",
        "credentials.json",
        "*.key",
        "*.pem",
        "*.p12",
        "*.pfx",
        "**/__pycache__/**",
        "*.pyc",
        "*.pyo",
        "*.pyd",
        ".Python",
        "env/",
        "venv/",
        "ENV/",
        "node_modules/",
        ".vscode/",
        ".idea/",
        "*.log",
        ".DS_Store",
        "Thumbs.db",
    ]

    def __init__(self, workspace_path: Path):
        """
        Initialize Git Manager.

        Args:
            workspace_path: Path to project workspace directory
        """
        self.workspace_path = Path(workspace_path)
        self._repo: Optional[Repo] = None
        self._ensure_workspace_exists()

    def _ensure_workspace_exists(self):
        """Ensure workspace directory exists."""
        self.workspace_path.mkdir(parents=True, exist_ok=True)

    def is_repository(self) -> bool:
        """
        Check if workspace is a git repository.

        Returns:
            True if git repository exists, False otherwise
        """
        try:
            self._repo = Repo(self.workspace_path)
            return True
        except InvalidGitRepositoryError:
            self._repo = None
            return False

    def initialize(
        self,
        config: GitConfig,
        force: bool = False
    ) -> Dict[str, Any]:
        """
        Initialize git repository with configuration.

        Args:
            config: Git configuration with user info
            force: Force re-initialization if repository exists

        Returns:
            Dictionary with initialization status

        Raises:
            ValueError: If config is invalid
            GitCommandError: If git operation fails
        """
        if not config.is_valid():
            raise ValueError(
                "Invalid git config: user_name and user_email required"
            )

        # Check if already initialized
        if self.is_repository() and not force:
            return {
                "success": True,
                "message": "Repository already initialized",
                "new_init": False,
            }

        try:
            # Initialize repository
            self._repo = Repo.init(self.workspace_path)

            # Configure user
            with self._repo.config_writer() as git_config:
                git_config.set_value("user", "name", config.user_name)
                git_config.set_value("user", "email", config.user_email)

            # Create default branch
            if not self._repo.heads:
                # Create initial commit to establish branch
                gitignore_path = self.workspace_path / ".gitignore"
                self._create_gitignore(gitignore_path)

                self._repo.index.add([".gitignore"])
                self._repo.index.commit(
                    "Initial commit: AutoCoder project initialized"
                )

                # Rename to default branch if needed
                if config.default_branch != "master":
                    current = self._repo.active_branch
                    self._repo.git.branch("-m", current.name, config.default_branch)

            # Add remote if provided
            if config.remote_url:
                self._add_remote("origin", config.remote_url)

            return {
                "success": True,
                "message": "Repository initialized successfully",
                "new_init": True,
                "branch": config.default_branch,
                "remote": config.remote_url is not None,
            }

        except Exception as e:
            return {
                "success": False,
                "message": f"Initialization failed: {str(e)}",
                "error": str(e),
            }

    def _create_gitignore(self, path: Path):
        """
        Create .gitignore file with standard patterns.

        Args:
            path: Path to .gitignore file
        """
        content = "# AutoCoder Generated .gitignore\n\n"
        content += "# Secrets and credentials\n"
        content += "\n".join([p for p in self.IGNORED_PATTERNS if "env" in p or "secret" in p or "cred" in p or "key" in p or "pem" in p or "p12" in p or "pfx" in p])
        content += "\n\n# Python\n"
        content += "\n".join([p for p in self.IGNORED_PATTERNS if "py" in p or "Python" in p or "venv" in p])
        content += "\n\n# Node.js\n"
        content += "node_modules/\n"
        content += "\n# IDEs\n"
        content += ".vscode/\n.idea/\n"
        content += "\n# OS\n"
        content += ".DS_Store\nThumbs.db\n"
        content += "\n# Logs\n"
        content += "*.log\n"

        path.write_text(content)

    def _add_remote(self, name: str, url: str):
        """Add git remote."""
        try:
            self._repo.create_remote(name, url)
        except Exception:
            # Remote might already exist
            remote = self._repo.remote(name)
            remote.set_url(url)

    def get_config(self) -> Optional[GitConfig]:
        """
        Get current git configuration.

        Returns:
            GitConfig object or None if not initialized
        """
        if not self.is_repository():
            return None

        try:
            reader = self._repo.config_reader()

            user_name = reader.get_value("user", "name", None)
            user_email = reader.get_value("user", "email", None)

            remote_url = None
            if "origin" in self._repo.remotes:
                remote_url = self._repo.remotes.origin.url

            current_branch = self._repo.active_branch.name if not self._repo.head.is_detached else "main"

            return GitConfig(
                user_name=user_name,
                user_email=user_email,
                remote_url=remote_url,
                default_branch=current_branch,
            )
        except Exception:
            return None

    def get_status(self) -> Optional[RepoStatus]:
        """
        Get detailed repository status.

        Returns:
            RepoStatus object or None if not initialized
        """
        if not self.is_repository():
            return None

        try:
            # Determine status
            status = GitStatus.CLEAN
            if self._repo.head.is_detached:
                status = GitStatus.DETACHED_HEAD
            elif self._repo.index.diff("HEAD") or self._repo.untracked_files:
                if self._repo.index.unmerged_blobs():
                    status = GitStatus.CONFLICTS
                elif self._repo.untracked_files:
                    status = GitStatus.UNTRACKED
                else:
                    status = GitStatus.MODIFIED

            # Get file lists
            modified_files = [item.a_path for item in self._repo.index.diff(None)]
            staged_files = [item.a_path for item in self._repo.index.diff("HEAD")]
            untracked_files = self._repo.untracked_files

            # Get branch info
            current_branch = self._repo.active_branch.name if not self._repo.head.is_detached else "HEAD"

            # Get remote tracking info
            ahead_commits = 0
            behind_commits = 0
            has_remote = False

            if "origin" in self._repo.remotes and not self._repo.head.is_detached:
                has_remote = True
                try:
                    tracking_branch = self._repo.active_branch.tracking_branch()
                    if tracking_branch:
                        ahead_commits = len(list(self._repo.iter_commits(f"{tracking_branch.name}..HEAD")))
                        behind_commits = len(list(self._repo.iter_commits(f"HEAD..{tracking_branch.name}")))
                except Exception:
                    pass

            return RepoStatus(
                status=status,
                current_branch=current_branch,
                is_dirty=self._repo.is_dirty(),
                modified_files=modified_files,
                untracked_files=untracked_files,
                staged_files=staged_files,
                ahead_commits=ahead_commits,
                behind_commits=behind_commits,
                has_remote=has_remote,
            )

        except Exception as e:
            print(f"Error getting repo status: {e}")
            return None

    def get_branches(self) -> List[str]:
        """
        Get list of all branches.

        Returns:
            List of branch names
        """
        if not self.is_repository():
            return []

        return [head.name for head in self._repo.heads]

    def create_branch(self, name: str, checkout: bool = False) -> Dict[str, Any]:
        """
        Create a new branch.

        Args:
            name: Branch name
            checkout: Whether to checkout the new branch

        Returns:
            Dictionary with operation status
        """
        if not self.is_repository():
            return {"success": False, "error": "Not a git repository"}

        try:
            new_branch = self._repo.create_head(name)

            if checkout:
                new_branch.checkout()

            return {
                "success": True,
                "branch": name,
                "checked_out": checkout,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }

    def checkout_branch(self, name: str) -> Dict[str, Any]:
        """
        Checkout an existing branch.

        Args:
            name: Branch name

        Returns:
            Dictionary with operation status
        """
        if not self.is_repository():
            return {"success": False, "error": "Not a git repository"}

        try:
            self._repo.git.checkout(name)
            return {
                "success": True,
                "branch": name,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }

    def is_file_ignored(self, file_path: str) -> bool:
        """
        Check if a file should be ignored based on patterns.

        Args:
            file_path: Path to file relative to workspace

        Returns:
            True if file matches ignore patterns
        """
        from fnmatch import fnmatch

        for pattern in self.IGNORED_PATTERNS:
            if fnmatch(file_path, pattern):
                return True
            # Check if any parent directory matches
            parts = Path(file_path).parts
            for part in parts:
                if fnmatch(part, pattern):
                    return True

        return False

    def validate_health(self) -> Dict[str, Any]:
        """
        Validate repository health.

        Returns:
            Dictionary with health check results
        """
        health = {
            "initialized": False,
            "configured": False,
            "has_commits": False,
            "has_remote": False,
            "is_clean": False,
            "issues": [],
        }

        if not self.is_repository():
            health["issues"].append("Repository not initialized")
            return health

        health["initialized"] = True

        # Check configuration
        config = self.get_config()
        if config and config.is_valid():
            health["configured"] = True
        else:
            health["issues"].append("Git user not configured")

        # Check commits
        try:
            list(self._repo.iter_commits(max_count=1))
            health["has_commits"] = True
        except Exception:
            health["issues"].append("No commits yet")

        # Check remote
        if "origin" in self._repo.remotes:
            health["has_remote"] = True
        else:
            health["issues"].append("No remote configured")

        # Check if clean
        if not self._repo.is_dirty() and not self._repo.untracked_files:
            health["is_clean"] = True
        else:
            health["issues"].append("Working directory has uncommitted changes")

        return health


def create_git_manager(workspace_path: Path) -> GitManager:
    """
    Factory function to create GitManager instance.

    Args:
        workspace_path: Path to project workspace

    Returns:
        GitManager instance
    """
    return GitManager(workspace_path)
