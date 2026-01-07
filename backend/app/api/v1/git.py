"""
Git API endpoints - RESTful API for git operations.

Provides endpoints for:
- Repository initialization and configuration
- Status checking
- Manual commit/push operations
- Configuration management
- Branch operations

Author: AutoCoder Development Team
Version: 1.0.0
"""

from pathlib import Path
from typing import Optional, List, Dict, Any

from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel, Field

from app.git import (
    create_git_manager,
    create_auto_commit,
    create_auto_push,
    GitConfig,
    CommitContext,
    CommitType,
    PushConfig,
    ConflictStrategy,
)
from app.storage.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from app.storage.models import Project


router = APIRouter(prefix="/git", tags=["git"])


# ================== Request/Response Schemas ==================

class GitConfigRequest(BaseModel):
    """Git configuration request."""
    user_name: str = Field(..., description="Git user name")
    user_email: str = Field(..., description="Git user email")
    remote_url: Optional[str] = Field(None, description="Remote repository URL")
    default_branch: str = Field("main", description="Default branch name")


class GitInitRequest(BaseModel):
    """Repository initialization request."""
    project_id: int = Field(..., description="Project ID")
    config: GitConfigRequest = Field(..., description="Git configuration")
    force: bool = Field(False, description="Force re-initialization")


class CommitRequest(BaseModel):
    """Manual commit request."""
    project_id: int = Field(..., description="Project ID")
    message: Optional[str] = Field(None, description="Commit message (auto-generated if not provided)")
    commit_type: CommitType = Field(CommitType.CHORE, description="Commit type")
    task_name: str = Field(..., description="Task name for message generation")
    task_description: Optional[str] = Field(None, description="Task description")
    phase: Optional[str] = Field(None, description="Phase name")
    files: Optional[List[str]] = Field(None, description="Specific files to commit")
    validate: bool = Field(True, description="Validate files before commit")


class PushRequest(BaseModel):
    """Manual push request."""
    project_id: int = Field(..., description="Project ID")
    branch: Optional[str] = Field(None, description="Branch to push (current branch if not specified)")
    force: bool = Field(False, description="Force push")


class PushConfigRequest(BaseModel):
    """Push configuration request."""
    enabled: bool = Field(False, description="Enable auto-push")
    interval_minutes: int = Field(30, ge=1, le=1440, description="Push interval in minutes")
    remote_name: str = Field("origin", description="Remote name")
    branch: Optional[str] = Field(None, description="Branch to push")
    conflict_strategy: ConflictStrategy = Field(ConflictStrategy.ABORT, description="Conflict resolution strategy")
    retry_attempts: int = Field(3, ge=1, le=10, description="Number of retry attempts")
    retry_delay_seconds: int = Field(5, ge=1, le=60, description="Delay between retries")


class BranchRequest(BaseModel):
    """Branch operation request."""
    project_id: int = Field(..., description="Project ID")
    branch_name: str = Field(..., description="Branch name")
    checkout: bool = Field(False, description="Checkout branch after creation")


# ================== Helper Functions ==================

async def get_project_workspace(project_id: int, db: AsyncSession) -> Path:
    """Get project workspace path."""
    result = await db.execute(
        "SELECT id, name FROM projects WHERE id = :id",
        {"id": project_id}
    )
    project = result.first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found"
        )

    workspace_path = Path("data") / "projects" / str(project_id) / "workspace"
    return workspace_path


# ================== Endpoints ==================

@router.post("/init")
async def initialize_repository(
    request: GitInitRequest,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Initialize git repository for a project.

    Creates a new git repository in the project workspace with the provided configuration.
    """
    workspace_path = await get_project_workspace(request.project_id, db)

    git_manager = create_git_manager(workspace_path)

    config = GitConfig(
        user_name=request.config.user_name,
        user_email=request.config.user_email,
        remote_url=request.config.remote_url,
        default_branch=request.config.default_branch,
    )

    result = git_manager.initialize(config, force=request.force)

    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result.get("error", "Initialization failed")
        )

    return result


@router.get("/status/{project_id}")
async def get_repository_status(
    project_id: int,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get git repository status for a project.

    Returns information about current branch, modified files, commits ahead/behind, etc.
    """
    workspace_path = await get_project_workspace(project_id, db)

    git_manager = create_git_manager(workspace_path)

    if not git_manager.is_repository():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Git repository not initialized"
        )

    repo_status = git_manager.get_status()

    if not repo_status:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get repository status"
        )

    return repo_status.to_dict()


@router.get("/config/{project_id}")
async def get_git_config(
    project_id: int,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get git configuration for a project.

    Returns user name, email, remote URL, and current branch.
    """
    workspace_path = await get_project_workspace(project_id, db)

    git_manager = create_git_manager(workspace_path)

    config = git_manager.get_config()

    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Git repository not initialized or config not found"
        )

    return config.to_dict()


@router.post("/commit")
async def create_commit(
    request: CommitRequest,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Create a git commit for project changes.

    Commits specified files (or all safe files if not specified) with generated message.
    """
    workspace_path = await get_project_workspace(request.project_id, db)

    git_manager = create_git_manager(workspace_path)

    if not git_manager.is_repository():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Git repository not initialized"
        )

    auto_commit = create_auto_commit(git_manager)

    context = CommitContext(
        commit_type=request.commit_type,
        task_name=request.task_name,
        task_description=request.task_description,
        phase=request.phase,
    )

    result = auto_commit.commit(
        context=context,
        files=request.files,
        validate=request.validate,
    )

    if not result.success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result.error or "Commit failed"
        )

    return result.to_dict()


@router.post("/push")
async def push_commits(
    request: PushRequest,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Push commits to remote repository.

    Pushes commits from specified branch (or current branch) to remote.
    """
    workspace_path = await get_project_workspace(request.project_id, db)

    git_manager = create_git_manager(workspace_path)

    if not git_manager.is_repository():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Git repository not initialized"
        )

    auto_push = create_auto_push(git_manager)

    result = auto_push.push(
        branch=request.branch,
        force=request.force,
    )

    if result.status in ["failed", "auth_failed"]:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result.error or "Push failed"
        )

    return result.to_dict()


@router.get("/remote/status/{project_id}")
async def get_remote_status(
    project_id: int,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get remote repository status.

    Returns information about connection, tracking branch, ahead/behind commits, etc.
    """
    workspace_path = await get_project_workspace(project_id, db)

    git_manager = create_git_manager(workspace_path)

    if not git_manager.is_repository():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Git repository not initialized"
        )

    auto_push = create_auto_push(git_manager)

    return auto_push.check_remote_status()


@router.get("/branches/{project_id}")
async def list_branches(
    project_id: int,
    db: AsyncSession = Depends(get_db)
) -> List[str]:
    """
    List all branches in the repository.

    Returns list of branch names.
    """
    workspace_path = await get_project_workspace(project_id, db)

    git_manager = create_git_manager(workspace_path)

    if not git_manager.is_repository():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Git repository not initialized"
        )

    return git_manager.get_branches()


@router.post("/branches/create")
async def create_branch(
    request: BranchRequest,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Create a new branch.

    Creates a new branch and optionally checks it out.
    """
    workspace_path = await get_project_workspace(request.project_id, db)

    git_manager = create_git_manager(workspace_path)

    if not git_manager.is_repository():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Git repository not initialized"
        )

    result = git_manager.create_branch(
        name=request.branch_name,
        checkout=request.checkout
    )

    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result.get("error", "Branch creation failed")
        )

    return result


@router.post("/branches/checkout")
async def checkout_branch(
    request: BranchRequest,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Checkout an existing branch.

    Switches to the specified branch.
    """
    workspace_path = await get_project_workspace(request.project_id, db)

    git_manager = create_git_manager(workspace_path)

    if not git_manager.is_repository():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Git repository not initialized"
        )

    result = git_manager.checkout_branch(name=request.branch_name)

    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result.get("error", "Checkout failed")
        )

    return result


@router.get("/log/{project_id}")
async def get_commit_log(
    project_id: int,
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
) -> List[Dict[str, Any]]:
    """
    Get commit history.

    Returns list of recent commits with metadata.
    """
    workspace_path = await get_project_workspace(project_id, db)

    git_manager = create_git_manager(workspace_path)

    if not git_manager.is_repository():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Git repository not initialized"
        )

    commits = []
    for commit in git_manager._repo.iter_commits(max_count=limit):
        commits.append({
            "sha": commit.hexsha,
            "author": commit.author.name,
            "email": commit.author.email,
            "message": commit.message,
            "timestamp": commit.committed_datetime.isoformat(),
        })

    return commits


@router.get("/health/{project_id}")
async def check_repository_health(
    project_id: int,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Check repository health.

    Returns health check information including initialization, configuration, commits, etc.
    """
    workspace_path = await get_project_workspace(project_id, db)

    git_manager = create_git_manager(workspace_path)

    return git_manager.validate_health()
