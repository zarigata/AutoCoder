"""
Pydantic schemas for API request/response models.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# Project schemas
class ProjectCreate(BaseModel):
    """Request schema for creating a new project."""

    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    requirements: str = Field(..., min_length=1)
    tech_stack: Optional[List[str]] = None
    constraints: Optional[List[str]] = None
    existing_code: bool = False
    workspace_path: Optional[str] = None


class ProjectUpdate(BaseModel):
    """Request schema for updating a project."""

    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    requirements: Optional[str] = None
    state: Optional[str] = None
    git_user_name: Optional[str] = None
    git_user_email: Optional[str] = None
    git_repo_url: Optional[str] = None
    git_auto_push: Optional[bool] = None
    git_push_interval: Optional[int] = None


class ProjectResponse(BaseModel):
    """Response schema for project details."""

    id: str
    name: str
    description: Optional[str]
    requirements: Optional[str]
    state: str
    created_at: datetime
    updated_at: Optional[datetime]
    git_user_name: Optional[str]
    git_user_email: Optional[str]
    git_repo_url: Optional[str]
    git_auto_push: bool
    git_push_interval: int

    class Config:
        from_attributes = True


# Plan schemas
class PlanGenerateRequest(BaseModel):
    """Request schema for generating a plan."""

    requirements: Optional[str] = None  # If None, use project requirements
    tech_stack: Optional[List[str]] = None
    constraints: Optional[List[str]] = None
    existing_code: bool = False


class PlanResponse(BaseModel):
    """Response schema for plan details."""

    id: str
    project_id: str
    version: int
    requirements: Optional[str]
    approved: bool
    approved_at: Optional[datetime]
    created_at: datetime
    structure: Optional[Dict[str, Any]]
    success_criteria: Optional[List[str]]
    json_file_path: Optional[str]
    markdown_file_path: Optional[str]

    class Config:
        from_attributes = True


class PlanWithContent(BaseModel):
    """Response schema for plan with JSON and Markdown content."""

    id: str
    project_id: str
    version: int
    requirements: Optional[str]
    approved: bool
    approved_at: Optional[datetime]
    created_at: datetime
    plan_json: Dict[str, Any]
    plan_markdown: str
    task_count: int


class PlanApproveRequest(BaseModel):
    """Request schema for approving a plan."""

    approved: bool = True
    modified_structure: Optional[Dict[str, Any]] = None  # If user edited plan


class PlanEditRequest(BaseModel):
    """Request schema for editing a plan before approval."""

    structure: Dict[str, Any]  # Updated plan structure
    markdown: Optional[str] = None  # Updated markdown (optional)


# Task schemas
class TaskResponse(BaseModel):
    """Response schema for task details."""

    id: str
    project_id: str
    plan_id: str
    parent_id: Optional[str]
    title: str
    description: Optional[str]
    task_type: str
    status: str
    assigned_agent: Optional[str]
    priority: int
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


# Execution schemas
class ExecutionStartRequest(BaseModel):
    """Request schema for starting execution."""

    plan_id: str
    config: Optional[Dict[str, Any]] = None


class ExecutionResponse(BaseModel):
    """Response schema for execution details."""

    id: str
    project_id: str
    state: str
    iteration_count: int
    current_task_id: Optional[str]
    total_tasks: int
    completed_tasks: int
    failed_tasks: int
    progress_percentage: float
    started_at: datetime
    paused_at: Optional[datetime]
    resumed_at: Optional[datetime]
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class ExecutionControlRequest(BaseModel):
    """Request schema for execution control (pause/resume/stop)."""

    action: str = Field(..., pattern="^(pause|resume|stop)$")


# WebSocket message schemas
class WSMessage(BaseModel):
    """Base WebSocket message."""

    type: str
    data: Dict[str, Any]


class WSTaskUpdate(BaseModel):
    """WebSocket task update message."""

    type: str = "task_update"
    task_id: str
    status: str
    progress: Optional[float] = None
    message: Optional[str] = None


class WSLogEntry(BaseModel):
    """WebSocket log entry message."""

    type: str = "log_entry"
    level: str  # info, warning, error, debug
    message: str
    timestamp: datetime
    task_id: Optional[str] = None


class WSUserInputRequired(BaseModel):
    """WebSocket message requesting user input."""

    type: str = "user_input_required"
    reason: str  # secrets, git_config, manual_test
    message: str
    task_id: Optional[str] = None
    input_schema: Optional[Dict[str, Any]] = None


class WSAftermathPrompt(BaseModel):
    """WebSocket aftermath prompt message."""

    type: str = "aftermath_prompt"
    message: str
    success_criteria: List[str]
    completed_tasks: int
    failed_tasks: int


class WSExecutionState(BaseModel):
    """WebSocket execution state change message."""

    type: str = "execution_state"
    state: str
    progress_percentage: float
    message: Optional[str] = None


# LLM Usage schemas
class LLMUsageResponse(BaseModel):
    """Response schema for LLM usage statistics."""

    provider: str
    model: str
    tokens_input: int
    tokens_output: int
    cost: float
    request_type: str
    success: bool
    timestamp: datetime

    class Config:
        from_attributes = True


class LLMUsageSummary(BaseModel):
    """Summary of LLM usage for a project."""

    total_requests: int
    successful_requests: int
    failed_requests: int
    total_tokens_input: int
    total_tokens_output: int
    total_cost: float
    by_provider: Dict[str, Dict[str, Any]]  # provider -> stats
    by_model: Dict[str, Dict[str, Any]]  # model -> stats
