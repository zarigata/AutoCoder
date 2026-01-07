"""
API endpoints for project management.
"""

from datetime import datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.schemas import (
    PlanApproveRequest,
    PlanEditRequest,
    PlanGenerateRequest,
    PlanResponse,
    PlanWithContent,
    ProjectCreate,
    ProjectResponse,
    ProjectUpdate,
)
from app.core.plan_generator import PlanGenerator
from app.core.plan_storage import PlanStorage
from app.storage.database import get_db
from app.storage.models import Plan, Project, ProjectState

router = APIRouter(prefix="/projects", tags=["projects"])

# Initialize plan components
plan_generator = PlanGenerator()
plan_storage = PlanStorage()


@router.get("/")
async def list_projects(db: AsyncSession = Depends(get_db)):
    """List all projects."""
    result = await db.execute(select(Project))
    projects = result.scalars().all()
    return {
        "projects": [
            {
                "id": p.id,
                "name": p.name,
                "state": p.state.value,
                "created_at": p.created_at.isoformat(),
            }
            for p in projects
        ]
    }


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str, db: AsyncSession = Depends(get_db)):
    """Get project details."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )

    return project


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate, db: AsyncSession = Depends(get_db)
):
    """
    Create a new project.

    This creates the project in CREATED state. Next step is to generate
    a plan using POST /{project_id}/generate-plan.
    """
    project = Project(
        id=str(uuid4()),
        name=project_data.name,
        description=project_data.description,
        requirements=project_data.requirements,
        state=ProjectState.CREATED,
        config_json={
            "tech_stack": project_data.tech_stack or [],
            "constraints": project_data.constraints or [],
            "existing_code": project_data.existing_code,
            "workspace_path": project_data.workspace_path or "",
        },
    )

    db.add(project)
    await db.commit()
    await db.refresh(project)

    # Create project directories
    plan_storage.get_project_dir(project.id)
    plan_storage.create_logs_dir(project.id)
    plan_storage.create_checkpoints_dir(project.id)
    plan_storage.get_workspace_path(project.id)

    return project


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str, project_data: ProjectUpdate, db: AsyncSession = Depends(get_db)
):
    """Update project details."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )

    # Update fields
    update_data = project_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if hasattr(project, field):
            setattr(project, field, value)

    await db.commit()
    await db.refresh(project)

    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a project and all associated data."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )

    await db.execute(delete(Project).where(Project.id == project_id))
    await db.commit()

    return None


@router.post("/{project_id}/generate-plan", response_model=PlanWithContent)
async def generate_plan(
    project_id: str,
    plan_request: PlanGenerateRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate a detailed project plan using Planning Agent.

    The plan will be saved in both JSON and Markdown formats.
    After generation, the project enters AWAITING_APPROVAL state.
    """
    # Get project
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )

    # Update project state to PLANNING
    project.state = ProjectState.PLANNING
    await db.commit()

    # Use project requirements if not provided
    requirements = plan_request.requirements or project.requirements

    # Get workspace path
    workspace_path = str(plan_storage.get_workspace_path(project_id))

    # Generate plan using PlanGenerator
    try:
        plan_result = await plan_generator.generate_plan(
            project=project,
            requirements=requirements,
            tech_stack=plan_request.tech_stack,
            constraints=plan_request.constraints,
            existing_code=plan_request.existing_code,
            workspace_path=workspace_path,
        )
    except Exception as e:
        project.state = ProjectState.FAILED
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Plan generation failed: {str(e)}",
        )

    # Create Plan record
    plan = Plan(
        id=str(uuid4()),
        project_id=project_id,
        version=1,
        requirements=requirements,
        approved=False,
    )

    # Save plan files
    plan = await plan_storage.save_plan(
        plan=plan,
        project=project,
        plan_json=plan_result["plan_json"],
        plan_markdown=plan_result["plan_markdown"],
    )

    db.add(plan)

    # Update project state to AWAITING_APPROVAL
    project.state = ProjectState.AWAITING_APPROVAL
    await db.commit()
    await db.refresh(plan)

    return PlanWithContent(
        id=plan.id,
        project_id=plan.project_id,
        version=plan.version,
        requirements=plan.requirements,
        approved=plan.approved,
        approved_at=plan.approved_at,
        created_at=plan.created_at,
        plan_json=plan_result["plan_json"],
        plan_markdown=plan_result["plan_markdown"],
        task_count=plan_result["task_count"],
    )


@router.get("/{project_id}/plan", response_model=PlanWithContent)
async def get_plan(project_id: str, db: AsyncSession = Depends(get_db)):
    """Get project plan with JSON and Markdown content."""
    result = await db.execute(
        select(Plan).where(Plan.project_id == project_id).order_by(Plan.version.desc())
    )
    plan = result.scalar_one_or_none()

    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found"
        )

    # Load plan content
    plan_data = await plan_storage.load_plan(plan)

    # Count tasks
    task_count = 0
    for phase in plan_data["plan_json"].get("phases", []):
        task_count += len(phase.get("tasks", []))

    return PlanWithContent(
        id=plan.id,
        project_id=plan.project_id,
        version=plan.version,
        requirements=plan.requirements,
        approved=plan.approved,
        approved_at=plan.approved_at,
        created_at=plan.created_at,
        plan_json=plan_data["plan_json"],
        plan_markdown=plan_data["plan_markdown"],
        task_count=task_count,
    )


@router.patch("/{project_id}/plan", response_model=PlanWithContent)
async def edit_plan(
    project_id: str, edit_request: PlanEditRequest, db: AsyncSession = Depends(get_db)
):
    """
    Edit plan before approval.

    Allows user to modify the plan structure before approving it.
    """
    result = await db.execute(
        select(Plan).where(Plan.project_id == project_id).order_by(Plan.version.desc())
    )
    plan = result.scalar_one_or_none()

    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found"
        )

    if plan.approved:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot edit an approved plan",
        )

    # Update plan structure
    plan_storage.save_plan_json(project_id, edit_request.structure)

    # Update markdown if provided
    if edit_request.markdown:
        plan_storage.save_plan_markdown(project_id, edit_request.markdown)

    # Update plan in database
    plan.structure = edit_request.structure

    await db.commit()
    await db.refresh(plan)

    # Load updated plan
    plan_data = await plan_storage.load_plan(plan)

    # Count tasks
    task_count = 0
    for phase in plan_data["plan_json"].get("phases", []):
        task_count += len(phase.get("tasks", []))

    return PlanWithContent(
        id=plan.id,
        project_id=plan.project_id,
        version=plan.version,
        requirements=plan.requirements,
        approved=plan.approved,
        approved_at=plan.approved_at,
        created_at=plan.created_at,
        plan_json=plan_data["plan_json"],
        plan_markdown=plan_data["plan_markdown"],
        task_count=task_count,
    )


@router.post("/{project_id}/approve-plan", response_model=PlanResponse)
async def approve_plan(
    project_id: str,
    approve_request: PlanApproveRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Approve or reject the project plan.

    Once approved, the project can be executed.
    """
    # Get project and plan
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )

    result = await db.execute(
        select(Plan).where(Plan.project_id == project_id).order_by(Plan.version.desc())
    )
    plan = result.scalar_one_or_none()

    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found"
        )

    # Apply modifications if provided
    if approve_request.modified_structure:
        plan.structure = approve_request.modified_structure
        plan_storage.save_plan_json(project_id, approve_request.modified_structure)

    # Approve or reject
    plan.approved = approve_request.approved
    plan.approved_at = datetime.utcnow() if approve_request.approved else None

    # Update project state
    if approve_request.approved:
        project.state = ProjectState.EXECUTING
    else:
        project.state = ProjectState.PLANNING

    await db.commit()
    await db.refresh(plan)

    return plan
