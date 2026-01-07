# Phase 5: Planning System - Implementation Documentation

## Overview

Phase 5 implements the complete planning system with plan generation, storage, approval workflow, and visualization. This phase enables users to create projects, generate detailed plans using the Planning Agent, review plans in multiple formats, edit plans before approval, and approve plans for execution.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Planning System                         │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │   Frontend   │───▶│   REST API   │───▶│   Storage    │  │
│  │  PlanViewer  │◀───│   Endpoints  │◀───│    Layer     │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│                              │                     │          │
│                              │                     │          │
│                              ▼                     ▼          │
│                      ┌──────────────┐    ┌──────────────┐  │
│                      │Plan Generator│    │ PlanStorage  │  │
│                      │  (Phase 4)   │    │(JSON + MD)   │  │
│                      └──────────────┘    └──────────────┘  │
│                              │                               │
│                              ▼                               │
│                      ┌──────────────┐                       │
│                      │Planning Agent│                       │
│                      │  (Phase 3)   │                       │
│                      └──────────────┘                       │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

## Components Implemented

### 1. Plan Storage (`backend/app/core/plan_storage.py`)

**Purpose**: Manages plan persistence in both database and file system.

**Key Features**:
- Dual storage: JSON (structured) + Markdown (human-readable)
- Project directory structure management
- Plan file loading and saving
- Workspace, logs, and checkpoints directory creation

**Key Methods**:
```python
class PlanStorage:
    def save_plan_json(project_id: str, plan_data: Dict) -> str
    def save_plan_markdown(project_id: str, markdown_content: str) -> str
    def load_plan_json(project_id: str) -> Optional[Dict]
    def load_plan_markdown(project_id: str) -> Optional[str]
    async def save_plan(plan: Plan, project: Project, plan_json: Dict, plan_markdown: str) -> Plan
    async def load_plan(plan: Plan) -> Dict
```

**File Structure**:
```
data/
└── projects/
    └── {project_id}/
        ├── plan.json          # Structured plan
        ├── plan.md            # Markdown plan
        ├── workspace/         # Code generation workspace
        ├── logs/              # Execution logs
        └── checkpoints/       # State checkpoints
```

**Usage Example**:
```python
storage = PlanStorage()

# Save plan
json_path = storage.save_plan_json(project_id, plan_data)
md_path = storage.save_plan_markdown(project_id, markdown_content)

# Load plan
plan_data = storage.load_plan_json(project_id)
markdown = storage.load_plan_markdown(project_id)
```

### 2. API Schemas (`backend/app/api/v1/schemas.py`)

**Purpose**: Pydantic models for API request/response validation.

**Key Schemas**:

**ProjectCreate**:
```python
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str]
    requirements: str
    tech_stack: Optional[List[str]]
    constraints: Optional[List[str]]
    existing_code: bool = False
    workspace_path: Optional[str]
```

**PlanGenerateRequest**:
```python
class PlanGenerateRequest(BaseModel):
    requirements: Optional[str]  # Uses project requirements if None
    tech_stack: Optional[List[str]]
    constraints: Optional[List[str]]
    existing_code: bool = False
```

**PlanWithContent**:
```python
class PlanWithContent(BaseModel):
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
```

**PlanApproveRequest**:
```python
class PlanApproveRequest(BaseModel):
    approved: bool = True
    modified_structure: Optional[Dict[str, Any]]  # User edits
```

**PlanEditRequest**:
```python
class PlanEditRequest(BaseModel):
    structure: Dict[str, Any]  # Updated plan structure
    markdown: Optional[str]  # Updated markdown (optional)
```

### 3. Project API Endpoints (`backend/app/api/v1/projects.py`)

**Purpose**: Complete REST API for project and plan management.

**Endpoints Implemented**:

#### Project Management

**`POST /api/v1/projects`** - Create new project
```python
@router.post("/", response_model=ProjectResponse)
async def create_project(project_data: ProjectCreate, db: AsyncSession)
```
- Creates project in CREATED state
- Sets up project directory structure
- Returns project details

**`GET /api/v1/projects`** - List all projects
```python
@router.get("/")
async def list_projects(db: AsyncSession)
```

**`GET /api/v1/projects/{project_id}`** - Get project details
```python
@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str, db: AsyncSession)
```

**`PATCH /api/v1/projects/{project_id}`** - Update project
```python
@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: str, project_data: ProjectUpdate, db: AsyncSession)
```

**`DELETE /api/v1/projects/{project_id}`** - Delete project
```python
@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: str, db: AsyncSession)
```

#### Plan Management

**`POST /api/v1/projects/{project_id}/generate-plan`** - Generate plan
```python
@router.post("/{project_id}/generate-plan", response_model=PlanWithContent)
async def generate_plan(project_id: str, plan_request: PlanGenerateRequest, db: AsyncSession)
```
- Uses PlanGenerator from Phase 4
- Calls Planning Agent to create structured plan
- Saves plan in JSON and Markdown formats
- Moves project to AWAITING_APPROVAL state
- Returns plan with content

**`GET /api/v1/projects/{project_id}/plan`** - Get plan
```python
@router.get("/{project_id}/plan", response_model=PlanWithContent)
async def get_plan(project_id: str, db: AsyncSession)
```
- Retrieves latest plan version
- Loads JSON and Markdown content
- Returns plan with task count

**`PATCH /api/v1/projects/{project_id}/plan`** - Edit plan
```python
@router.patch("/{project_id}/plan", response_model=PlanWithContent)
async def edit_plan(project_id: str, edit_request: PlanEditRequest, db: AsyncSession)
```
- Allows editing plan before approval
- Updates both JSON and Markdown
- Cannot edit approved plans

**`POST /api/v1/projects/{project_id}/approve-plan`** - Approve/reject plan
```python
@router.post("/{project_id}/approve-plan", response_model=PlanResponse)
async def approve_plan(project_id: str, approve_request: PlanApproveRequest, db: AsyncSession)
```
- Approves or rejects plan
- Optional last-minute modifications
- Moves project to EXECUTING state if approved
- Moves to PLANNING state if rejected

### 4. Frontend PlanViewer Component

**Purpose**: React component for visualizing and interacting with plans.

**File**: `frontend/src/components/PlanViewer/PlanViewer.tsx`

**Features**:
- Three view modes: Task View, Markdown, JSON
- Task cards with detailed information
- Phase-based organization
- Approval/rejection/editing controls
- Responsive design with modern UI

**Props Interface**:
```typescript
interface PlanViewerProps {
  planJson: PlanData;
  planMarkdown: string;
  projectId: string;
  taskCount: number;
  approved: boolean;
  onApprove?: () => void;
  onReject?: () => void;
  onEdit?: () => void;
}
```

**Task Card Features**:
- Task title and description
- Task type badge (coding, testing, debugging, etc.)
- Complexity indicator (low, medium, high)
- Acceptance criteria list
- Files to create/modify
- Dependencies count
- Subtasks list

**Styling**:
- Modern card-based UI
- Color-coded task types and complexity
- Gradient phase headers
- Hover effects and transitions
- Responsive scrollbars

### 5. WebSocket Manager Fix

**Purpose**: Fixed missing export for execution engine integration.

**File**: `backend/app/websocket/manager.py`

**Added Function**:
```python
def get_websocket_manager() -> ConnectionManager:
    """Get the global WebSocket manager instance."""
    return manager
```

This fixes the import error in `execution_engine.py` that was blocking the backend from starting.

## Workflow

### Complete Planning Workflow

```
1. User creates project
   POST /api/v1/projects
   {
     "name": "My App",
     "requirements": "Build a REST API...",
     "tech_stack": ["Python", "FastAPI"],
     "constraints": ["Use async/await"]
   }
   ↓
   Project created in CREATED state

2. System generates plan
   POST /api/v1/projects/{id}/generate-plan
   {
     "tech_stack": ["Python", "FastAPI"],
     "constraints": ["Use async/await"]
   }
   ↓
   Planning Agent creates detailed plan
   Plan saved as JSON + Markdown
   Project moves to AWAITING_APPROVAL

3. User reviews plan
   GET /api/v1/projects/{id}/plan
   ↓
   Returns plan with JSON, Markdown, and task count
   PlanViewer displays in frontend

4. User edits plan (optional)
   PATCH /api/v1/projects/{id}/plan
   {
     "structure": {...},  // Modified plan
     "markdown": "..."    // Optional updated markdown
   }
   ↓
   Plan updated, still awaiting approval

5. User approves plan
   POST /api/v1/projects/{id}/approve-plan
   {
     "approved": true,
     "modified_structure": {...}  // Optional final edits
   }
   ↓
   Plan approved
   Project moves to EXECUTING state
   Ready for execution engine (Phase 4)
```

## Database Models

### Plan Model (Already existed from Phase 1)

```python
class Plan(Base):
    __tablename__ = "plans"

    id = Column(String, primary_key=True)
    project_id = Column(String, ForeignKey("projects.id"))
    version = Column(Integer, default=1)
    requirements = Column(Text)
    approved = Column(Boolean, default=False)
    approved_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

    # JSON storage for structured plan
    structure = Column(JSON)  # Task hierarchy and phases
    success_criteria = Column(JSON)

    # File paths
    json_file_path = Column(String)
    markdown_file_path = Column(String)

    # Relationships
    project = relationship("Project", back_populates="plan")
    tasks = relationship("Task", back_populates="plan")
```

### Project States

```python
class ProjectState(str, PyEnum):
    CREATED = "created"
    PLANNING = "planning"
    AWAITING_APPROVAL = "awaiting_approval"  # Phase 5 workflow
    EXECUTING = "executing"
    PAUSED = "paused"
    COMPLETED = "completed"
    AFTERMATH = "aftermath"
    FAILED = "failed"
    CANCELLED = "cancelled"
```

## Testing

### API Testing

**Create Project**:
```bash
curl -X POST http://localhost:8000/api/v1/projects \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Project",
    "requirements": "Build a simple TODO API",
    "tech_stack": ["Python", "FastAPI"],
    "existing_code": false
  }'
```

**Generate Plan**:
```bash
curl -X POST http://localhost:8000/api/v1/projects/{project_id}/generate-plan \
  -H "Content-Type: application/json" \
  -d '{
    "tech_stack": ["Python", "FastAPI"],
    "constraints": ["Use async/await", "SQLAlchemy ORM"]
  }'
```

**Get Plan**:
```bash
curl http://localhost:8000/api/v1/projects/{project_id}/plan
```

**Approve Plan**:
```bash
curl -X POST http://localhost:8000/api/v1/projects/{project_id}/approve-plan \
  -H "Content-Type: application/json" \
  -d '{"approved": true}'
```

### Expected Results

1. **Plan Generation**: Should return structured JSON with phases, tasks, subtasks, dependencies
2. **Plan Files**: Should create `plan.json` and `plan.md` in `data/projects/{id}/`
3. **State Transitions**: CREATED → PLANNING → AWAITING_APPROVAL → EXECUTING
4. **Task Count**: Should match total tasks across all phases

## Integration with Other Phases

### Phase 1 (Foundation)
- Uses Project and Plan database models
- Stores data in SQLite database
- Uses FastAPI routing infrastructure

### Phase 2 (LLM Integration)
- Plan generation uses LLM router (indirectly through Planning Agent)
- LLM calls tracked in LLMUsage table

### Phase 3 (Agent System)
- PlanGenerator calls Planning Agent to create plans
- Planning Agent returns structured JSON and Markdown

### Phase 4 (Execution Engine)
- PlanGenerator.load_plan_into_task_manager() converts plan to tasks
- Execution engine executes approved plans
- Task dependencies from plan loaded into TaskManager

## Files Created/Modified

### Backend (5 files, ~800+ lines)
1. `backend/app/core/plan_storage.py` - 252 lines (NEW)
2. `backend/app/api/v1/schemas.py` - 254 lines (NEW)
3. `backend/app/api/v1/projects.py` - 376 lines (MODIFIED, +300 lines)
4. `backend/app/core/__init__.py` - 23 lines (MODIFIED, +2 lines)
5. `backend/app/websocket/manager.py` - 135 lines (MODIFIED, +5 lines)

### Frontend (3 files, ~600+ lines)
1. `frontend/src/components/PlanViewer/PlanViewer.tsx` - 239 lines (NEW)
2. `frontend/src/components/PlanViewer/PlanViewer.css` - 357 lines (NEW)
3. `frontend/src/components/PlanViewer/index.ts` - 2 lines (NEW)

### Documentation
1. `docs/PHASE_5_PLANNING_SYSTEM.md` - This file

**Total Phase 5**: ~1,400+ lines of new/modified code

## Success Criteria

Phase 5 is complete when:
- ✅ Users can create projects via API
- ✅ System can generate plans using Planning Agent
- ✅ Plans saved in both JSON and Markdown formats
- ✅ Plans stored in database with file path references
- ✅ Users can retrieve and view plans
- ✅ Users can edit plans before approval
- ✅ Users can approve or reject plans
- ✅ Approved plans trigger state transition to EXECUTING
- ✅ Frontend PlanViewer displays plans in three formats
- ✅ Plan approval workflow prevents editing after approval

## Known Issues

1. **Python 3.14 Compatibility**: Gemini client has protobuf incompatibility with Python 3.14. Gemini is disabled with graceful fallback to Claude/Ollama.
2. **Frontend Integration**: PlanViewer component created but not yet integrated into main App.tsx (requires Phase 9 web interface completion).

## Next Steps

**Phase 6: MCP Framework**
- Implement MCP server base classes
- Create MCP registry and client
- Build Chrome Analyzer MCP
- Add MCP management UI

The planning system is now ready to generate, store, visualize, and approve project plans!
