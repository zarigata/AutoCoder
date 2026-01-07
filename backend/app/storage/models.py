"""
SQLAlchemy models for AutoCoder database schema.
Defines all database tables and relationships.
"""

from datetime import datetime
from enum import Enum as PyEnum
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, relationship


# Enums
class ProjectState(str, PyEnum):
    """Project execution states."""

    CREATED = "created"
    PLANNING = "planning"
    AWAITING_APPROVAL = "awaiting_approval"
    EXECUTING = "executing"
    PAUSED = "paused"
    COMPLETED = "completed"
    AFTERMATH = "aftermath"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskStatus(str, PyEnum):
    """Task execution status."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"
    SKIPPED = "skipped"


class TaskType(str, PyEnum):
    """Types of tasks that can be executed."""

    CODING = "coding"
    TESTING = "testing"
    DEBUGGING = "debugging"
    RESEARCH = "research"
    DOCUMENTATION = "documentation"
    REQUEST_SECRETS = "request_secrets"
    GIT_CONFIG = "git_config"
    MANUAL_INTERVENTION = "manual_intervention"


class ExecutionState(str, PyEnum):
    """Execution engine states."""

    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class ErrorType(str, PyEnum):
    """Types of errors that can occur."""

    KNOWLEDGE_GAP = "knowledge_gap"
    API_ERROR = "api_error"
    TIMEOUT = "timeout"
    VALIDATION_ERROR = "validation_error"
    DEPENDENCY_ERROR = "dependency_error"
    UNKNOWN = "unknown"


# Base class
class Base(DeclarativeBase):
    """Base class for all database models."""

    pass


# Models
class Project(Base):
    """Main project entity."""

    __tablename__ = "projects"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    requirements = Column(Text)
    state = Column(Enum(ProjectState), default=ProjectState.CREATED, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Git configuration
    git_user_name = Column(String)
    git_user_email = Column(String)
    git_repo_url = Column(String)
    git_auto_push = Column(Boolean, default=False)
    git_push_interval = Column(Integer, default=3600)  # seconds

    # Configuration
    config_json = Column(JSON)  # Additional project-specific config

    # Relationships
    plan = relationship("Plan", back_populates="project", uselist=False, cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")
    executions = relationship("Execution", back_populates="project", cascade="all, delete-orphan")
    checkpoints = relationship("Checkpoint", back_populates="project", cascade="all, delete-orphan")
    llm_usage = relationship("LLMUsage", back_populates="project", cascade="all, delete-orphan")


class Plan(Base):
    """Project plan with task hierarchy."""

    __tablename__ = "plans"

    id = Column(String, primary_key=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    version = Column(Integer, default=1)
    requirements = Column(Text)
    approved = Column(Boolean, default=False)
    approved_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # JSON storage for structured plan
    structure = Column(JSON)  # Task hierarchy and phases
    success_criteria = Column(JSON)  # List of success criteria

    # File paths
    json_file_path = Column(String)  # Path to plan.json
    markdown_file_path = Column(String)  # Path to plan.md

    # Relationships
    project = relationship("Project", back_populates="plan")
    tasks = relationship("Task", back_populates="plan", cascade="all, delete-orphan")


class Task(Base):
    """Individual task in the project plan."""

    __tablename__ = "tasks"

    id = Column(String, primary_key=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    plan_id = Column(String, ForeignKey("plans.id"), nullable=False)
    parent_id = Column(String, ForeignKey("tasks.id"), nullable=True)

    # Task details
    title = Column(String, nullable=False)
    description = Column(Text)
    task_type = Column(Enum(TaskType), nullable=False)
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING, nullable=False)

    # Execution details
    assigned_agent = Column(String)  # Name of agent handling this task
    estimated_duration = Column(Integer)  # minutes
    actual_duration = Column(Integer)  # minutes
    priority = Column(Integer, default=5)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)

    # Dependencies
    dependencies = Column(JSON)  # List of task IDs this task depends on

    # Results and errors
    result_json = Column(JSON)  # Task execution result
    error_type = Column(Enum(ErrorType))
    error_message = Column(Text)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)

    # Relationships
    project = relationship("Project", back_populates="tasks")
    plan = relationship("Plan", back_populates="tasks")
    parent = relationship("Task", remote_side=[id], backref="subtasks")


class Execution(Base):
    """Execution session for a project."""

    __tablename__ = "executions"

    id = Column(String, primary_key=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)

    # Execution state
    state = Column(Enum(ExecutionState), nullable=False)
    iteration_count = Column(Integer, default=0)
    current_task_id = Column(String, ForeignKey("tasks.id"))

    # Progress tracking
    total_tasks = Column(Integer, default=0)
    completed_tasks = Column(Integer, default=0)
    failed_tasks = Column(Integer, default=0)
    progress_percentage = Column(Float, default=0.0)

    # Timestamps
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    paused_at = Column(DateTime)
    resumed_at = Column(DateTime)
    completed_at = Column(DateTime)

    # Configuration
    config_json = Column(JSON)  # Execution-specific configuration

    # Relationships
    project = relationship("Project", back_populates="executions")


class LLMUsage(Base):
    """LLM API usage tracking for cost management."""

    __tablename__ = "llm_usage"

    id = Column(String, primary_key=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    task_id = Column(String, ForeignKey("tasks.id"))

    # LLM details
    provider = Column(String, nullable=False)  # claude, gemini, ollama
    model = Column(String, nullable=False)
    tokens_input = Column(Integer)
    tokens_output = Column(Integer)
    cost = Column(Float, default=0.0)

    # Request details
    request_type = Column(String)  # planning, coding, debugging, etc.
    success = Column(Boolean, default=True)
    error_message = Column(Text)

    # Timestamp
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    project = relationship("Project", back_populates="llm_usage")


class Checkpoint(Base):
    """State checkpoints for recovery."""

    __tablename__ = "checkpoints"

    id = Column(String, primary_key=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)

    # Checkpoint details
    iteration = Column(Integer, nullable=False)
    state_snapshot = Column(JSON)  # Full execution state
    file_path = Column(String)  # Path to checkpoint JSON file

    # Metadata
    description = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    project = relationship("Project", back_populates="checkpoints")


class ResearchCache(Base):
    """Cached web research solutions."""

    __tablename__ = "research_cache"

    id = Column(String, primary_key=True)
    query = Column(String, unique=True, nullable=False, index=True)

    # Research results
    solution = Column(JSON)  # Structured solution data
    sources = Column(JSON)  # List of source URLs and metadata
    success_count = Column(Integer, default=0)  # How many times this solution worked

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_used = Column(DateTime)
    expiry_at = Column(DateTime)  # Optional expiration for cache invalidation


class MCPServer(Base):
    """Registered MCP servers."""

    __tablename__ = "mcp_servers"

    id = Column(String, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(Text)

    # Server details
    url = Column(String)
    enabled = Column(Boolean, default=True)
    capabilities = Column(JSON)  # List of capabilities

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_health_check = Column(DateTime)
    health_status = Column(String)  # healthy, unhealthy, unknown
