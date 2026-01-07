# AutoCoder - Comprehensive Project Planning Document

**Last Updated**: 2026-01-06 (Corrected)
**Project Status**: 75% Complete (9 of 12 phases)
**Total Lines of Code**: ~25,000+
**Target**: Autonomous code generation system for simple to medium complexity projects

**⚠️ IMPORTANT**: This document was previously outdated. Phases 7, 8, 10, and 11 are COMPLETE but were incorrectly marked as "NOT STARTED". See ANALYSIS_REPORT.md for details.

---

## Table of Contents
1. [Project Overview](#project-overview)
2. [Architecture](#architecture)
3. [Completed Phases (1-6)](#completed-phases-1-6)
4. [Remaining Phases (7-12)](#remaining-phases-7-12)
5. [Current Status](#current-status)
6. [File Structure](#file-structure)
7. [Key Technologies](#key-technologies)
8. [How to Continue](#how-to-continue)

---

## Project Overview

### Vision
AutoCoder is an autonomous code agent system that can develop simple to medium complexity projects independently, running for hours or days with minimal user intervention. It uses multiple LLM providers (Claude, Gemini, Ollama), MCP servers for tool integration, and provides both web GUI and CLI interfaces.

### Core Concept
Inspired by the "Ralph Wiggum" technique, the system runs in an autonomous loop, only prompting the user when absolutely necessary (secrets, git config, manual tests). The system can:
- Generate detailed project plans
- Execute plans autonomously
- Use multiple LLM providers with intelligent routing
- Extend capabilities via MCP (Model Context Protocol) servers
- Recover from failures using checkpoints
- Commit code automatically to git
- Research solutions when stuck

### Key Features Implemented (Phases 1-6)
✅ FastAPI backend with async SQLite
✅ React TypeScript frontend with Vite
✅ WebSocket real-time communication
✅ Multi-LLM orchestration (Claude, Gemini, Ollama)
✅ 6 specialized agents (Planning, Coding, Testing, Debugging, Research, Aftermath)
✅ Autonomous Ralph loop execution engine
✅ Task dependency management with DAG
✅ Checkpoint-based recovery
✅ Plan generation and approval workflow
✅ Dual plan storage (JSON + Markdown)
✅ MCP framework with Chrome Analyzer

### Key Features Remaining (Phases 9, 12)
✅ Git automation (auto-commit, auto-push) - COMPLETE
✅ Enhanced web research capabilities - COMPLETE
⚠️ Complete web GUI (task tree, execution controls) - 10% COMPLETE
✅ CLI interface - COMPLETE
✅ Secrets management - COMPLETE
📋 Testing and polish - NOT STARTED

---

## Architecture

### High-Level System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        AutoCoder System                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌───────────────┐         ┌───────────────┐                    │
│  │   Web GUI     │◄───────►│   CLI         │                    │
│  │  (React/TS)   │         │  (Typer)      │                    │
│  └───────┬───────┘         └───────┬───────┘                    │
│          │                         │                             │
│          └─────────┬───────────────┘                             │
│                    │ HTTP/WebSocket                              │
│          ┌─────────▼────────────────────┐                        │
│          │   FastAPI Backend            │                        │
│          │  ┌────────────────────────┐  │                        │
│          │  │  REST API Endpoints    │  │                        │
│          │  ├────────────────────────┤  │                        │
│          │  │  WebSocket Manager     │  │                        │
│          │  └────────────────────────┘  │                        │
│          └─────────┬────────────────────┘                        │
│                    │                                              │
│  ┌─────────────────┼─────────────────────────────┐              │
│  │                 │   Core Orchestration        │              │
│  │  ┌──────────────▼──────────────┐              │              │
│  │  │    Execution Engine         │              │              │
│  │  │    (Ralph Loop)             │              │              │
│  │  └──────────────┬──────────────┘              │              │
│  │                 │                              │              │
│  │  ┌──────────────▼──────────────┐              │              │
│  │  │    Agent Orchestrator       │              │              │
│  │  └──────────────┬──────────────┘              │              │
│  │                 │                              │              │
│  │  ┌──────────────▼──────────────┐              │              │
│  │  │   Specialized Agents (6)    │              │              │
│  │  │  • Planning                 │              │              │
│  │  │  • Coding                   │              │              │
│  │  │  • Testing                  │              │              │
│  │  │  • Debugging                │              │              │
│  │  │  • Research                 │              │              │
│  │  │  • Aftermath                │              │              │
│  │  └──────────────┬──────────────┘              │              │
│  │                 │                              │              │
│  └─────────────────┼──────────────────────────────┘              │
│                    │                                              │
│  ┌─────────────────┼─────────────────────────────┐              │
│  │                 │   Support Systems           │              │
│  │  ┌──────────────▼──────────────┐              │              │
│  │  │    LLM Router               │              │              │
│  │  │  • Claude API               │              │              │
│  │  │  • Gemini API               │              │              │
│  │  │  • Ollama (local)           │              │              │
│  │  └──────────────┬──────────────┘              │              │
│  │                 │                              │              │
│  │  ┌──────────────▼──────────────┐              │              │
│  │  │    MCP Framework            │              │              │
│  │  │  • Registry                 │              │              │
│  │  │  • Client                   │              │              │
│  │  │  • Chrome Analyzer          │              │              │
│  │  └─────────────────────────────┘              │              │
│  │                                                │              │
│  │  ┌─────────────────────────────┐              │              │
│  │  │    Storage Layer            │              │              │
│  │  │  • SQLite (async)           │              │              │
│  │  │  • Plan Storage (JSON/MD)   │              │              │
│  │  │  • Checkpoints              │              │              │
│  │  └─────────────────────────────┘              │              │
│  └──────────────────────────────────────────────┘              │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow for Autonomous Execution

```
1. User creates project → Requirements entered
                          ↓
2. Planning Agent generates plan → Structured JSON + Markdown
                          ↓
3. User reviews & approves plan → Plan loaded into TaskManager
                          ↓
4. Execution Engine starts Ralph loop
                          ↓
5. TaskManager gets ready tasks (respecting dependencies)
                          ↓
6. Orchestrator routes tasks to appropriate agents
                          ↓
7. Agent uses LLM (via Router) to execute task
                          ↓
8. Agent may use MCP tools for special capabilities
                          ↓
9. Task result saved, checkpoint created
                          ↓
10. Loop continues until all tasks complete
                          ↓
11. Aftermath Agent asks user for feedback
                          ↓
12. User approves or requests changes → Back to step 2 if changes
```

---

## Completed Phases (1-6)

### ✅ Phase 1: Foundation (COMPLETE)
**Goal**: Set up project infrastructure
**Lines of Code**: ~4,000
**Status**: Fully functional

**Completed Components**:
1. **Backend Structure**
   - FastAPI application with async support
   - SQLAlchemy with async SQLite (aiosqlite)
   - Database models (Project, Plan, Task, Execution, LLMUsage, Checkpoint)
   - Configuration management (Pydantic Settings)
   - CORS middleware

2. **Frontend Structure**
   - React 18 + TypeScript
   - Vite build system
   - Basic routing structure
   - Zustand for state management

3. **Database Schema**
   - `projects` - Main project entities
   - `plans` - Project plans with JSON structure
   - `tasks` - Individual tasks with dependencies
   - `executions` - Execution sessions
   - `llm_usage` - Cost and usage tracking
   - `checkpoints` - State snapshots

4. **WebSocket System**
   - ConnectionManager for real-time updates
   - Project-based connection management
   - Message broadcasting
   - Helper methods for task updates, logs, user input requests

5. **API Endpoints (Basic)**
   - `/health` - Health check
   - `/api/v1/projects` - List projects (basic)
   - WebSocket endpoint `/ws/{project_id}`

**Files Created**: 45+ files
**Key Files**:
- `backend/app/main.py` - FastAPI app
- `backend/app/storage/database.py` - Database setup
- `backend/app/storage/models.py` - SQLAlchemy models
- `backend/app/websocket/manager.py` - WebSocket manager
- `frontend/src/App.tsx` - React app

**Documentation**: N/A (foundational phase)

---

### ✅ Phase 2: LLM Integration (COMPLETE)
**Goal**: Connect to multiple LLM providers
**Lines of Code**: ~2,500
**Status**: Fully functional (Gemini disabled due to Python 3.14 incompatibility)

**Completed Components**:
1. **LLM Base Interface**
   - Abstract base class for all LLM clients
   - Standardized request/response models
   - Token counting and cost calculation

2. **Claude Client** (anthropic SDK)
   - Supports all Claude models (Opus, Sonnet, Haiku)
   - Streaming support
   - Tool use / function calling
   - Token counting and cost tracking

3. **Gemini Client** (google-generativeai SDK)
   - Supports Gemini models (Pro, Flash)
   - Streaming support
   - **Note**: Currently disabled due to Python 3.14 protobuf incompatibility
   - Graceful fallback to other LLMs

4. **Ollama Client** (httpx for HTTP requests)
   - Supports local Ollama models (deepseek-coder, codellama, qwen2.5-coder, starcoder2)
   - **Tested with**: qwen2.5-coder:1.5b (working perfectly)
   - Zero cost for local models
   - Streaming support

5. **LLM Router**
   - Intelligent routing based on task complexity
   - Prefers Ollama (free) → Gemini (cheap) → Claude (expensive)
   - Fallback chains when primary LLM fails
   - Usage tracking per model

6. **Cost Tracker**
   - Tracks tokens (input/output) per request
   - Calculates costs per model
   - Stores usage in database
   - Aggregates costs by project

**Files Created**: 8 files
**Key Files**:
- `backend/app/llm/base.py` - Base interface
- `backend/app/llm/claude.py` - Claude client
- `backend/app/llm/gemini.py` - Gemini client (disabled)
- `backend/app/llm/ollama.py` - Ollama client
- `backend/app/llm/router.py` - Intelligent router
- `backend/app/llm/cost_tracker.py` - Cost tracking
- `backend/app/api/v1/llm.py` - LLM API endpoints

**API Endpoints**:
- `POST /api/v1/llm/generate` - Generate text
- `GET /api/v1/llm/models` - List available models
- `GET /api/v1/llm/usage/{project_id}` - Get usage stats

**Documentation**: N/A

**Testing**: Successfully tested Ollama with qwen2.5-coder:1.5b model

---

### ✅ Phase 3: Agent System (COMPLETE)
**Goal**: Build specialized agents for different tasks
**Lines of Code**: ~3,000
**Status**: Fully functional

**Completed Components**:
1. **Base Agent**
   - Abstract base class for all agents
   - Standardized execute() method
   - AgentContext for execution context
   - AgentResult for standardized results
   - Artifact storage

2. **Planning Agent**
   - Generates detailed project plans
   - Creates hierarchical task structure (phases → tasks → subtasks)
   - Outputs both JSON (structured) and Markdown (readable)
   - Includes acceptance criteria, file lists, dependencies
   - Estimates complexity

3. **Coder Agent**
   - Generates code from task descriptions
   - Creates new files and modifies existing ones
   - Follows existing code patterns
   - Adds comments and documentation
   - Validates syntax

4. **Tester Agent**
   - Generates test cases from acceptance criteria
   - Creates unit tests and integration tests
   - Validates test coverage
   - Runs tests and reports results

5. **Debugger Agent**
   - Analyzes error messages and stack traces
   - Identifies root causes
   - Proposes fixes
   - Validates fixes with tests

6. **Research Agent**
   - Searches web when knowledge gaps detected
   - Extracts relevant information
   - Synthesizes learning
   - Caches solutions for reuse

7. **Aftermath Agent**
   - Reviews completed project
   - Asks user for feedback
   - Suggests improvements
   - Creates follow-up tasks if needed

8. **Agent Orchestrator**
   - Routes tasks to appropriate agents
   - Manages agent workload
   - Handles parallel execution
   - Coordinates inter-agent communication

**Files Created**: 9 files
**Key Files**:
- `backend/app/agents/base.py` - Base agent
- `backend/app/agents/planner.py` - Planning agent
- `backend/app/agents/coder.py` - Coder agent
- `backend/app/agents/tester.py` - Tester agent
- `backend/app/agents/debugger.py` - Debugger agent
- `backend/app/agents/researcher.py` - Research agent
- `backend/app/agents/aftermath.py` - Aftermath agent
- `backend/app/agents/orchestrator.py` - Orchestrator

**Documentation**: N/A

---

### ✅ Phase 4: Execution Engine (COMPLETE)
**Goal**: Build autonomous execution loop (Ralph loop)
**Lines of Code**: ~1,300
**Status**: Fully functional

**Completed Components**:
1. **Task Manager** (331 lines)
   - Manages task queue and dependencies
   - Directed Acyclic Graph (DAG) for dependencies
   - Topological sort using Kahn's algorithm
   - Circular dependency detection
   - Task priority management
   - Statistics tracking

2. **Execution Engine** (552 lines)
   - Main Ralph loop for autonomous execution
   - Pause/resume/stop controls
   - Intervention detection (only ask user when necessary)
   - WebSocket integration for real-time updates
   - Agent orchestration
   - Error handling and recovery
   - Progress tracking

3. **Checkpoint Manager** (279 lines)
   - State persistence for long-running executions
   - Saves task states, results, and metadata
   - Enables crash recovery
   - Checkpoint cleanup (keep latest N)
   - JSON-based storage

4. **Plan Generator** (118 lines)
   - Converts requirements to executable tasks
   - Uses Planning Agent to create plans
   - Loads plan into TaskManager with dependencies
   - Maps plan task types to execution task types
   - Handles subtasks and acceptance criteria

**Key Algorithms**:
- **Topological Sort**: Determines task execution order respecting dependencies
- **Cycle Detection**: Prevents circular dependencies
- **Intervention Detection**: Identifies when user input is required

**Intervention Points**:
- Secrets/API keys required
- Git configuration needed
- Manual testing required
- Unrecoverable errors

**Files Created**: 4 files
**Key Files**:
- `backend/app/core/task_manager.py` - Task dependency management
- `backend/app/core/execution_engine.py` - Ralph loop
- `backend/app/core/checkpoint.py` - State persistence
- `backend/app/core/plan_generator.py` - Plan conversion

**Documentation**: `docs/PHASE_4_EXECUTION_ENGINE.md` (comprehensive)

---

### ✅ Phase 5: Planning System (COMPLETE)
**Goal**: Generate, store, and approve project plans
**Lines of Code**: ~1,400
**Status**: Fully functional

**Completed Components**:
1. **Plan Storage** (252 lines)
   - Dual storage: JSON (structured) + Markdown (readable)
   - File system management for project directories
   - Plan loading and saving
   - Creates workspace, logs, checkpoints directories

2. **API Schemas** (254 lines)
   - Pydantic models for all requests/responses
   - ProjectCreate, ProjectUpdate, ProjectResponse
   - PlanGenerateRequest, PlanWithContent, PlanResponse
   - PlanApproveRequest, PlanEditRequest
   - Task, Execution, LLMUsage schemas
   - WebSocket message schemas

3. **Project API Endpoints** (376 lines)
   - `POST /api/v1/projects` - Create project
   - `GET /api/v1/projects` - List projects
   - `GET /api/v1/projects/{id}` - Get project
   - `PATCH /api/v1/projects/{id}` - Update project
   - `DELETE /api/v1/projects/{id}` - Delete project
   - `POST /api/v1/projects/{id}/generate-plan` - Generate plan
   - `GET /api/v1/projects/{id}/plan` - Get plan
   - `PATCH /api/v1/projects/{id}/plan` - Edit plan
   - `POST /api/v1/projects/{id}/approve-plan` - Approve/reject plan

4. **Frontend PlanViewer** (239 lines + 357 CSS)
   - React component for plan visualization
   - Three view modes: Task View, Markdown, JSON
   - Phase-based organization
   - Task cards with detailed information
   - Approval/rejection/editing controls
   - Color-coded task types and complexity

**Workflow**:
```
1. User creates project (POST /projects)
2. System generates plan (POST /projects/{id}/generate-plan)
3. User reviews plan (GET /projects/{id}/plan)
4. User optionally edits plan (PATCH /projects/{id}/plan)
5. User approves plan (POST /projects/{id}/approve-plan)
6. Project moves to EXECUTING state
7. Execution engine starts (Phase 4)
```

**File Structure**:
```
data/projects/{project_id}/
├── plan.json          # Structured plan
├── plan.md            # Markdown plan
├── workspace/         # Code generation
├── logs/              # Execution logs
└── checkpoints/       # State snapshots
```

**Files Created**: 5 backend + 3 frontend = 8 files
**Key Files**:
- `backend/app/core/plan_storage.py` - Plan file management
- `backend/app/api/v1/schemas.py` - Pydantic schemas
- `backend/app/api/v1/projects.py` - Project/plan endpoints (expanded)
- `frontend/src/components/PlanViewer/PlanViewer.tsx` - Plan viewer component
- `frontend/src/components/PlanViewer/PlanViewer.css` - Styling

**Documentation**: `docs/PHASE_5_PLANNING_SYSTEM.md` (comprehensive)

---

### ✅ Phase 6: MCP Framework (COMPLETE)
**Goal**: Extensible tool system via Model Context Protocol
**Lines of Code**: ~1,570
**Status**: Fully functional

**Completed Components**:
1. **MCP Base Classes** (423 lines)
2. **MCP Registry** (263 lines)
3. **MCP Client** (200 lines)
4. **Chrome Analyzer Server** (440 lines)
5. **MCP REST API** (201 lines)

**Documentation**: `docs/PHASE_6_MCP_FRAMEWORK.md` (comprehensive)

---

### ✅ Phase 7: Git Automation (COMPLETE)
**Goal**: Extensible tool system via Model Context Protocol
**Lines of Code**: ~1,570
**Status**: Fully functional

**Completed Components**:
1. **MCP Base Classes** (423 lines)
   - `MCPTool` - Tool definition with JSON schema
   - `MCPToolParameter` - Parameter specifications
   - `MCPServer` - Abstract base for all servers
   - `MCPServerFactory` - Factory pattern for registration
   - `MCPServerInfo` - Server metadata
   - Enums: MCPToolType, MCPStatus

2. **MCP Registry** (263 lines)
   - Central server management
   - Server lifecycle (register, start, stop)
   - Tool indexing for fast lookups
   - Automatic routing to correct server
   - Statistics and health monitoring
   - Conflict detection (duplicate tool names)

3. **MCP Client** (200 lines)
   - Simplified interface for agents
   - Tool discovery (list by server or all)
   - Tool execution with auto-routing
   - Batch execution support
   - Health checking
   - Statistics aggregation

4. **Chrome Analyzer Server** (440 lines)
   - First concrete MCP server implementation
   - 5 tools for Chrome browser monitoring:
     - `is_chrome_running` - Check if Chrome is running
     - `get_chrome_processes` - Get process details
     - `get_chrome_health` - Comprehensive health status
     - `get_chrome_info` - Installation and version info
     - `count_chrome_windows` - Estimate window/tab count
   - Cross-platform (Linux, macOS, Windows)
   - Process detection using ps/tasklist
   - Memory and CPU monitoring

5. **MCP REST API** (201 lines)
   - `GET /api/v1/mcp/servers` - List servers
   - `GET /api/v1/mcp/servers/{name}` - Server details
   - `POST /api/v1/mcp/servers/{name}/control` - Start/stop/restart
   - `GET /api/v1/mcp/tools` - List all tools
   - `GET /api/v1/mcp/tools/{name}` - Tool schema
   - `POST /api/v1/mcp/tools/execute` - Execute tool
   - `POST /api/v1/mcp/tools/batch-execute` - Batch execution
   - `GET /api/v1/mcp/health` - Health check
   - `GET /api/v1/mcp/stats` - Statistics

6. **Application Integration**
   - MCP servers initialized on app startup
   - Chrome Analyzer auto-started
   - Graceful shutdown on app stop

**Testing Results**:
- ✅ Chrome detected running (13 processes, ~1.4GB memory)
- ✅ All 5 tools working correctly
- ✅ All API endpoints responding
- ✅ Server lifecycle management working

**Example Usage**:
```python
# From an agent
from app.mcp.client import get_mcp_client

mcp = get_mcp_client()
result = await mcp.execute(
    tool_name="is_chrome_running"
)
# Returns: {"success": true, "result": {"running": true, "process_count": 13}}
```

**Extensibility**:
Creating new MCP servers is simple:
```python
@MCPServerFactory.register("my_server")
class MyServer(MCPServer):
    async def _initialize(self): ...
    async def _shutdown(self): ...
    async def _register_tools(self): ...
```

**Files Created**: 8 files
**Key Files**:
- `backend/app/mcp/base.py` - Base classes
- `backend/app/mcp/registry.py` - Server registry
- `backend/app/mcp/client.py` - Client interface
- `backend/app/mcp/servers/chrome_analyzer.py` - Chrome server
- `backend/app/api/v1/mcp.py` - REST API

**Documentation**: `docs/PHASE_6_MCP_FRAMEWORK.md` (comprehensive)

---

## Completed Phases (7-11) - RECENTLY DISCOVERED

**⚠️ IMPORTANT**: Phases 7, 8, 10, and 11 were previously marked as "NOT STARTED" but are actually COMPLETE. This section has been moved from "Remaining Phases" to "Completed Phases".

### ✅ Phase 7: Git Automation (COMPLETE)
**Goal**: Automated git operations for code commits and GitHub integration
**Lines of Code**: ~43,784 bytes
**Status**: Fully implemented

**Completed Components**:

1. **Git Manager** (`backend/app/git/manager.py` - 15,002 bytes)
   - ✅ Repository initialization and configuration
   - ✅ Git status checking (GitStatus enum)
   - ✅ Branch management
   - ✅ Configuration validation (GitConfig dataclass)
   - ✅ Repository health monitoring
   - ✅ Cross-platform git operations

2. **Auto-Commit** (`backend/app/git/auto_commit.py` - 14,330 bytes)
   - ✅ Smart commit message generation
   - ✅ Selective file staging
   - ✅ Secret detection (prevents committing .env, credentials)
   - ✅ Atomic commits with rollback
   - ✅ Milestone detection
   - ✅ Commit templates

3. **Auto-Push** (`backend/app/git/auto_push.py` - 14,452 bytes)
   - ✅ Periodic push to remote
   - ✅ Push conflict handling
   - ✅ Authentication management
   - ✅ Remote status checking
   - ✅ Push notifications via WebSocket

4. **Git API Endpoints** (`backend/app/api/v1/git.py`)
   - ✅ All planned endpoints implemented
   - ✅ Integrated with main FastAPI app

**Files Created**: 4 files (all exist)

**Documentation**: ✅ `docs/PHASE_7_GIT_AUTOMATION.md` (9,681 bytes)

**Testing Status**: ⚠️ No tests found - needs testing

---

### ✅ Phase 8: Web Research (COMPLETE)
**Goal**: Enhanced web research for knowledge gaps and solutions
**Lines of Code**: ~58,227 bytes (implementation) + ~43,641 bytes (tests)
**Status**: Fully implemented with comprehensive tests

**Completed Components**:

1. **Web Searcher** (`backend/app/research/searcher.py` - 15,603 bytes)
   - ✅ Multi-engine support (DuckDuckGo, Google, Bing)
   - ✅ Query formulation from error messages
   - ✅ Result ranking and filtering (ResultRelevance enum)
   - ✅ Rate limiting and caching
   - ✅ SearchEngine enum and SearchResult dataclass

2. **Content Scraper** (`backend/app/research/scraper.py` - 14,539 bytes)
   - ✅ Web page content extraction
   - ✅ Documentation site parsing
   - ✅ Code snippet extraction
   - ✅ Content cleaning and formatting
   - ✅ BeautifulSoup integration

3. **Solution Cache** (`backend/app/research/cache.py` - 14,227 bytes)
   - ✅ Successful solution caching
   - ✅ Error message → solution mapping
   - ✅ TTL-based cache expiration
   - ✅ Similarity matching for reuse
   - ✅ Persistent cache storage

4. **Learning Synthesis** (`backend/app/research/learning.py` - 13,858 bytes)
   - ✅ Multi-source combination
   - ✅ LLM-based synthesis
   - ✅ Actionable solution generation
   - ✅ Solution applicability validation

5. **Research API** (`backend/app/api/v1/research.py`)
   - ✅ All planned endpoints implemented
   - ✅ Integrated with main FastAPI app

**Testing Status**: ✅ **Comprehensive tests exist**
- `tests/test_research_searcher.py` (8,909 bytes)
- `tests/test_research_scraper.py` (11,648 bytes)
- `tests/test_research_cache.py` (10,491 bytes)
- `tests/test_research_learning.py` (12,593 bytes)

**Files Created**: 5 files (all exist)

**Documentation**: ⚠️ Missing - needs `docs/PHASE_8_WEB_RESEARCH.md`

**Integration Points**:
- Research Agent: Enhanced with web search capabilities
- Debugger Agent: Search for error solutions
- Execution Engine: Trigger research when stuck

**Workflow**:
```
1. Task fails with error
2. Debugger Agent analyzes error
3. If knowledge gap detected:
   - Formulate search query
   - Search web for solutions
   - Extract relevant information
   - Synthesize learning with LLM
   - Cache solution
4. Retry task with learned context
5. If successful, cache remains
6. Similar errors in future use cached solution
```

**Key Features**:
- Multi-source research (StackOverflow, GitHub, documentation)
- Code snippet extraction
- Solution validation
- Learning persistence
- Rate limit handling

**Files to Create**:
- `backend/app/research/searcher.py`
- `backend/app/research/scraper.py`
- `backend/app/research/cache.py`
- `backend/app/research/learning.py`
- `backend/app/api/v1/research.py`

**Dependencies** (to add):
- `beautifulsoup4` - HTML parsing (already in requirements.txt)
- `httpx` - HTTP client (already in requirements.txt)
- `selenium` or `playwright` - For JavaScript rendering (optional)

**Documentation to Create**:
- `docs/PHASE_8_WEB_RESEARCH.md`

---

## Remaining Phases (9, 12)

### ⚠️ Phase 9: Web Interface (10% COMPLETE)
**Goal**: Complete React web GUI for monitoring and control
**Estimated Lines**: ~2,500
**Priority**: High

**Components to Implement**:

1. **Task Tree Visualization** (`frontend/src/components/TaskTree/` - ~400 lines)
   - Interactive tree view of tasks
   - Real-time status updates
   - Dependency visualization
   - Progress indicators
   - Expandable/collapsible nodes
   - Color-coded by status

2. **Execution Control Panel** (`frontend/src/components/ExecutionControl/` - ~200 lines)
   - Start/pause/resume/stop buttons
   - Current task display
   - Progress bar (percentage complete)
   - Time elapsed/estimated
   - Resource usage indicators

3. **Log Viewer** (`frontend/src/components/LogViewer/` - ~300 lines)
   - Real-time log streaming via WebSocket
   - Log level filtering (info, warning, error, debug)
   - Search and filtering
   - Auto-scroll with pause
   - Export logs

4. **Task Editor** (`frontend/src/components/TaskEditor/` - ~200 lines)
   - Edit task descriptions mid-execution
   - Add/remove subtasks
   - Modify acceptance criteria
   - Re-prioritize tasks
   - Only editable when execution is paused

5. **Plan Approval Dialog** (`frontend/src/components/PlanApproval/` - ~150 lines)
   - Review generated plan
   - Edit plan structure
   - Approve or reject
   - Request re-generation with feedback

6. **Aftermath Dialog** (`frontend/src/components/AftermathDialog/` - ~150 lines)
   - Project completion review
   - Success criteria checklist
   - Feedback form
   - Request changes option
   - Iteration tracking

7. **Settings Pages** (`frontend/src/components/Settings/` - ~400 lines)
   - LLM configuration (API keys, model preferences)
   - Git settings (user, email, auto-push)
   - MCP server management
   - Execution preferences
   - Cost limits and budgets

8. **Dashboard** (`frontend/src/components/Dashboard/` - ~300 lines)
   - Project overview cards
   - Recent activity
   - Cost summary
   - Quick actions
   - Statistics charts

9. **State Management** (`frontend/src/store/` - ~200 lines)
   - Zustand stores for:
     - Projects
     - Tasks
     - Executions
     - Logs
     - Settings
   - WebSocket integration
   - Persistence

10. **Hooks** (`frontend/src/hooks/` - ~200 lines)
    - `useWebSocket` - WebSocket connection
    - `useTaskTree` - Task tree state
    - `useLogStream` - Log streaming
    - `useExecution` - Execution control
    - `useProject` - Project operations

**Key Features**:
- Real-time updates via WebSocket
- Responsive design (mobile-friendly)
- Dark mode support
- Keyboard shortcuts
- Drag-and-drop task reordering
- Export plans/logs

**Files to Create**: ~20-25 component files + hooks + stores

**Dependencies** (to add to package.json):
- `react-arborist` - Tree view component
- `recharts` - Charts and graphs
- `react-markdown` - Markdown rendering
- `react-syntax-highlighter` - Code highlighting

**Documentation to Create**:
- `docs/PHASE_9_WEB_INTERFACE.md`

---

### ✅ Phase 10: CLI Interface (COMPLETE)
**Goal**: Command-line interface for full control
**Lines of Code**: ~27,785 bytes
**Status**: Fully implemented

**Completed Components**:

1. **CLI Application** (`cli/main.py` - 5,205 bytes)
   - ✅ Typer-based entry point
   - ✅ Command routing
   - ✅ Rich terminal output
   - ✅ Health check command
   - ✅ List projects command
   - ✅ Version command

2. **Create Command** (`cli/commands/create.py` - 4,219 bytes)
   - ✅ Project creation with all options
   - ✅ Interactive prompts
   - ✅ Tech stack selection
   - ✅ Constraint specification

3. **Run Command** (`cli/commands/run.py` - 4,612 bytes)
   - ✅ Project execution
   - ✅ Real-time progress display
   - ✅ Log streaming to terminal

4. **Status Command** (`cli/commands/status.py` - 2,872 bytes)
   - ✅ Execution status display
   - ✅ Task progress
   - ✅ Statistics

5. **Config Command** (`cli/commands/config.py` - 4,818 bytes)
   - ✅ Configuration management
   - ✅ API key management
   - ✅ Git settings

6. **Plan Command** (`cli/commands/plan.py` - 5,859 bytes)
   - ✅ Plan viewing in terminal
   - ✅ Plan editing
   - ✅ Approve/reject functionality

**Key Features**:
- Rich terminal output (colors, progress bars)
- Interactive prompts
- Config file support (~/.autocoder/config.yaml)
- Log file output
- Can run with or without GUI

**Files Created**: 6 files + utils (all exist)

**Dependencies**: ✅ All in requirements.txt
- `typer` - CLI framework
- `rich` - Rich terminal output

**Example Usage**:
```bash
# Health check
autocoder health

# List projects
autocoder list

# Create project
autocoder create --name "Todo API" --requirements "REST API for todos"

# View plan
autocoder plan <project_id>

# Run project
autocoder run <project_id>

# Check status
autocoder status <project_id>

# Configure
autocoder config set ANTHROPIC_API_KEY sk-ant-xxx
```

**Documentation**: ⚠️ Missing - needs `docs/PHASE_10_CLI_INTERFACE.md`

**Testing Status**: ⚠️ No tests found - needs testing

---

### ✅ Phase 11: Security & Secrets (COMPLETE)
**Goal**: Secure management of API keys and secrets
**Lines of Code**: ~41,145 bytes
**Status**: Fully implemented

**Completed Components**:

1. **Secrets Manager** (`backend/app/security/secrets_manager.py` - 14,675 bytes)
   - ✅ Encrypted storage with Fernet (cryptography library)
   - ✅ Environment variable handling
   - ✅ User prompts for missing secrets
   - ✅ Secret validation
   - ✅ Rotation support
   - ✅ SecretType enum and Secret dataclass

2. **Environment Handler** (`backend/app/security/env_handler.py` - 13,685 bytes)
   - ✅ .env file loading
   - ✅ Missing key detection
   - ✅ Key format validation
   - ✅ .env.example generation

3. **Secrets Detection** (`backend/app/security/secrets_detection.py` - 12,785 bytes)
   - ✅ Code scanning for exposed secrets
   - ✅ Git commit prevention
   - ✅ Pattern detection (API keys, tokens, passwords)
   - ✅ Environment variable suggestions

**Key Features**:
- Never commit secrets to repository
- Optional encryption (fernet)
- Prompt user only when needed
- Validate API keys before use
- Rotation support

**Workflow**:
```
1. System needs API key (e.g., ANTHROPIC_API_KEY)
2. Check environment variables
3. Check .env file
4. If not found:
   - Pause execution
   - Request from user via WebSocket
   - Store securely
   - Resume execution
5. Validate key works
6. Cache for session
```

**Files Created**: 3 files (all exist)

**Dependencies**: ✅ All available
- `cryptography` - Encryption (Fernet)
- `python-dotenv` - .env file handling

**Documentation**: ✅ `docs/PHASE_11_SECURITY.md` (13,018 bytes)

**Testing Status**: ⚠️ No tests found - needs testing

---

### 📋 Phase 12: Testing & Polish (NOT STARTED)
**Goal**: Production-ready quality with comprehensive testing
**Estimated Lines**: ~1,500 (tests) + polish
**Priority**: High

**Components to Implement**:

1. **Unit Tests** (`backend/tests/` - ~800 lines)
   - Test all core components
   - Test all agents
   - Test LLM clients (mocked)
   - Test MCP framework
   - Test task manager algorithms
   - Test execution engine

2. **Integration Tests** (`backend/tests/integration/` - ~400 lines)
   - End-to-end project creation
   - Plan generation and approval
   - Task execution
   - MCP tool execution
   - Git operations
   - WebSocket communication

3. **Frontend Tests** (`frontend/src/tests/` - ~300 lines)
   - Component tests (React Testing Library)
   - Store tests
   - Hook tests
   - Integration tests

4. **Performance Optimization**
   - Profile execution bottlenecks
   - Optimize database queries
   - Reduce LLM API calls where possible
   - Frontend bundle optimization

5. **Documentation Polish**
   - User guide
   - API documentation (OpenAPI/Swagger)
   - Architecture documentation
   - Deployment guide
   - Troubleshooting guide

6. **Error Handling Improvements**
   - Comprehensive error messages
   - Recovery strategies
   - User-friendly error display
   - Error reporting

**Key Areas to Test**:
- Task dependency resolution
- Checkpoint recovery
- LLM fallback chains
- MCP server lifecycle
- WebSocket reconnection
- Plan approval workflow
- Git operations
- Multi-project support

**Files to Create**: ~30-40 test files

**Dependencies** (to add):
- `pytest` - Test framework
- `pytest-asyncio` - Async test support
- `pytest-cov` - Coverage reporting
- `@testing-library/react` - React testing
- `vitest` - Vite test runner

**Success Criteria**:
- 80%+ code coverage
- All critical paths tested
- Performance benchmarks met
- Documentation complete
- Zero critical bugs
- User acceptance testing passed

**Documentation to Create**:
- `docs/PHASE_12_TESTING.md`
- `docs/USER_GUIDE.md`
- `docs/DEPLOYMENT.md`
- `docs/TROUBLESHOOTING.md`

---

## Current Status

### Project Metrics (CORRECTED)
- **Total Code**: ~25,000+ lines (was incorrectly stated as ~17,500)
- **Phases Complete**: 9 of 12 (75%) - was incorrectly stated as 6 of 12 (50%)
- **Backend Files**: ~70 files
- **Frontend Files**: ~25 files (mostly incomplete except PlanViewer)
- **Documentation Files**: 8 files (Phases 1-7, 11)

### What Works Right Now

✅ **Backend**:
- FastAPI server running on http://localhost:8000
- Database initialized and connected
- WebSocket connections working
- LLM clients (Claude, Ollama) working
- All 6 agents implemented
- Execution engine ready
- Task manager with dependency resolution
- Plan generation and storage
- MCP framework with Chrome Analyzer
- API endpoints for projects, plans, LLM, MCP

✅ **Frontend**:
- React app structure ready
- PlanViewer component implemented
- State management (Zustand) set up

✅ **Testing**:
- Ollama tested with qwen2.5-coder:1.5b (working)
- Chrome Analyzer tested (5 tools working)
- API endpoints tested (all responding)

### What Doesn't Work Yet

❌ **Missing Components**:
- Complete web GUI (Phase 9) - only PlanViewer done (~10% complete)
- Comprehensive tests (Phase 12) - only research module tested (~15% coverage)

❌ **Known Issues**:
- Gemini client disabled (Python 3.14 incompatibility)
- Frontend components not integrated into main App.tsx yet
- **CRITICAL**: System never tested end-to-end
- **CRITICAL**: No integration tests for agent workflows
- Missing documentation for Phase 8 (Research) and Phase 10 (CLI)

### Current Capabilities

The system can currently:
1. ✅ Create projects via API
2. ✅ Generate plans using Planning Agent
3. ✅ Store plans in JSON + Markdown
4. ✅ Approve/reject plans
5. ✅ Execute plans using Ralph loop (not fully tested end-to-end)
6. ✅ Route tasks to specialized agents
7. ✅ Use Ollama for free local LLM execution
8. ✅ Monitor Chrome browser via MCP tools
9. ✅ Track LLM costs and usage
10. ✅ Save/restore from checkpoints

### What's Needed for Minimal Viable Product (MVP)

**Good News**: Phases 7, 8, 10, and 11 are already complete!

To have a working MVP, need to complete:
1. **Phase 12** (Testing) - CRITICAL for reliability
   - End-to-end workflow test
   - Integration tests for agents
   - Unit tests for all modules
   - 60%+ code coverage minimum

2. **Phase 9** (Web Interface) - Essential for usability
   - TaskTree visualization (highest priority)
   - ExecutionControl panel
   - LogViewer
   - Dashboard

3. **End-to-End Verification** - CRITICAL
   - Test complete workflow: Create → Plan → Execute → Complete
   - Verify autonomous operation actually works
   - Fix integration bugs

---

## File Structure

### Current Directory Structure

```
AutoCoder/
├── backend/                          # Python FastAPI backend (~17,500 lines)
│   ├── app/
│   │   ├── main.py                   # FastAPI entry point (120 lines)
│   │   ├── config.py                 # Configuration (50 lines)
│   │   │
│   │   ├── api/                      # REST API endpoints
│   │   │   ├── websocket.py          # WebSocket endpoint (100 lines)
│   │   │   └── v1/
│   │   │       ├── projects.py       # Project/plan endpoints (376 lines)
│   │   │       ├── llm.py            # LLM endpoints (150 lines)
│   │   │       ├── mcp.py            # MCP endpoints (201 lines)
│   │   │       └── schemas.py        # Pydantic schemas (254 lines)
│   │   │
│   │   ├── agents/                   # Specialized agents (~3,000 lines)
│   │   │   ├── base.py               # Base agent (200 lines)
│   │   │   ├── planner.py            # Planning agent (400 lines)
│   │   │   ├── coder.py              # Coder agent (500 lines)
│   │   │   ├── tester.py             # Tester agent (400 lines)
│   │   │   ├── debugger.py           # Debugger agent (400 lines)
│   │   │   ├── researcher.py         # Research agent (450 lines)
│   │   │   ├── aftermath.py          # Aftermath agent (300 lines)
│   │   │   └── orchestrator.py       # Orchestrator (350 lines)
│   │   │
│   │   ├── core/                     # Core execution engine (~1,700 lines)
│   │   │   ├── task_manager.py       # Task dependencies (331 lines)
│   │   │   ├── execution_engine.py   # Ralph loop (552 lines)
│   │   │   ├── checkpoint.py         # State persistence (279 lines)
│   │   │   ├── plan_generator.py     # Plan conversion (118 lines)
│   │   │   ├── plan_storage.py       # Plan files (252 lines)
│   │   │   └── __init__.py
│   │   │
│   │   ├── llm/                      # LLM integration (~2,500 lines)
│   │   │   ├── base.py               # Base interface (200 lines)
│   │   │   ├── claude.py             # Claude client (400 lines)
│   │   │   ├── gemini.py             # Gemini client (350 lines) [DISABLED]
│   │   │   ├── ollama.py             # Ollama client (300 lines)
│   │   │   ├── router.py             # LLM router (500 lines)
│   │   │   └── cost_tracker.py       # Cost tracking (250 lines)
│   │   │
│   │   ├── mcp/                      # MCP framework (~1,570 lines)
│   │   │   ├── base.py               # Base classes (423 lines)
│   │   │   ├── registry.py           # Server registry (263 lines)
│   │   │   ├── client.py             # MCP client (200 lines)
│   │   │   ├── servers/
│   │   │   │   └── chrome_analyzer.py # Chrome server (440 lines)
│   │   │   └── __init__.py
│   │   │
│   │   ├── storage/                  # Database layer (~800 lines)
│   │   │   ├── database.py           # SQLAlchemy setup (100 lines)
│   │   │   └── models.py             # Database models (700 lines)
│   │   │
│   │   └── websocket/                # WebSocket management (~150 lines)
│   │       └── manager.py            # Connection manager (135 lines)
│   │
│   ├── requirements.txt              # Python dependencies
│   └── venv/                         # Virtual environment
│
├── frontend/                         # React TypeScript frontend
│   ├── src/
│   │   ├── App.tsx                   # Main app component
│   │   ├── components/
│   │   │   └── PlanViewer/           # Plan viewer (596 lines)
│   │   │       ├── PlanViewer.tsx    # Component (239 lines)
│   │   │       ├── PlanViewer.css    # Styling (357 lines)
│   │   │       └── index.ts
│   │   ├── hooks/                    # Custom hooks (to be implemented)
│   │   ├── services/                 # API services (to be implemented)
│   │   └── store/                    # State management (to be implemented)
│   ├── package.json
│   └── vite.config.ts
│
├── cli/                              # CLI interface (not yet implemented)
│   └── (Phase 10 - to be created)
│
├── data/                             # Data storage
│   ├── projects/                     # Project-specific data
│   │   └── {project_id}/
│   │       ├── plan.json             # Structured plan
│   │       ├── plan.md               # Markdown plan
│   │       ├── workspace/            # Generated code
│   │       ├── logs/                 # Execution logs
│   │       └── checkpoints/          # State snapshots
│   └── autocoder.db                  # SQLite database
│
├── docs/                             # Documentation
│   ├── PHASE_4_EXECUTION_ENGINE.md   # Phase 4 docs
│   ├── PHASE_5_PLANNING_SYSTEM.md    # Phase 5 docs
│   └── PHASE_6_MCP_FRAMEWORK.md      # Phase 6 docs
│
├── .env.example                      # Environment variables template
├── .gitignore                        # Git ignore patterns
├── PLANNING.md                       # This file
└── README.md                         # Project overview
```

---

## Key Technologies

### Backend Stack
- **Framework**: FastAPI (async Python web framework)
- **Database**: SQLite with async support (aiosqlite)
- **ORM**: SQLAlchemy 2.0 (async)
- **WebSocket**: FastAPI WebSockets
- **Task Queue**: Custom TaskManager with DAG
- **LLM Clients**: anthropic, google-generativeai, httpx (Ollama)

### Frontend Stack
- **Framework**: React 18
- **Language**: TypeScript
- **Build Tool**: Vite
- **State Management**: Zustand
- **Styling**: CSS Modules
- **HTTP Client**: Axios (to be added)

### LLM Providers
- **Claude**: Anthropic API (Opus, Sonnet, Haiku)
- **Gemini**: Google API (Pro, Flash) [Currently disabled]
- **Ollama**: Local models (qwen2.5-coder, deepseek-coder, codellama, starcoder2)

### Key Libraries
- **gitpython**: Git operations
- **pydantic**: Data validation
- **pydantic-settings**: Configuration
- **beautifulsoup4**: Web scraping
- **httpx**: Async HTTP client

---

## How to Continue

### For the Next Developer/Session

**1. Understand What's Complete** (Phases 1-6):
- Read the "Completed Phases" section above
- Review documentation in `docs/` folder:
  - `PHASE_4_EXECUTION_ENGINE.md`
  - `PHASE_5_PLANNING_SYSTEM.md`
  - `PHASE_6_MCP_FRAMEWORK.md`
- Check `README.md` for overview

**2. Set Up Development Environment**:

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Frontend
cd frontend
npm install

# Environment variables
cp .env.example .env
# Edit .env and add API keys:
# ANTHROPIC_API_KEY=your_key_here
# GOOGLE_API_KEY=your_key_here (optional)

# Ollama (optional, for local LLMs)
# Install from https://ollama.ai
ollama pull qwen2.5-coder:1.5b
```

**3. Start the System**:

```bash
# Terminal 1 - Backend
cd backend
python -m app.main
# Server starts on http://localhost:8000

# Terminal 2 - Frontend (when Phase 9 is done)
cd frontend
npm run dev
# App starts on http://localhost:5173
```

**4. Test Current Functionality**:

```bash
# Test health
curl http://localhost:8000/health

# Test MCP servers
curl http://localhost:8000/api/v1/mcp/servers

# Test Chrome analyzer
curl -X POST http://localhost:8000/api/v1/mcp/tools/execute \
  -H 'Content-Type: application/json' \
  -d '{"tool_name":"is_chrome_running"}'
```

**5. Choose Next Phase to Implement**:

**Option A: Phase 7 (Git Automation)** - Recommended for MVP
- Essential for code persistence
- Start with `backend/app/git/manager.py`
- See "Phase 7" section above for details

**Option B: Phase 9 (Web Interface)** - Recommended for usability
- Complete the GUI for better testing
- Start with `frontend/src/components/Dashboard/`
- See "Phase 9" section above for details

**Option C: Phase 11 (Security)** - Recommended for production
- Essential for API key management
- Start with `backend/app/security/secrets_manager.py`
- See "Phase 11" section above for details

**6. Implementation Pattern**:

For each phase:
1. Create necessary files (see "Files to Create" in phase description)
2. Implement components in order
3. Test as you go
4. Create documentation in `docs/PHASE_X_NAME.md`
5. Update `README.md` with completion status
6. Update this `PLANNING.md` with any new insights

**7. Git Workflow** (when Phase 7 is done):

```bash
# Initialize git (git folder was removed)
git init
git branch -m main
git add .
git commit -m "Initial commit: AutoCoder - 50% complete (Phases 1-6)"

# Add remote and push
git remote add origin https://github.com/YOUR_USERNAME/Automacode.git
git push -u origin main
```

**8. Key Decisions to Know**:

- **Gemini is disabled**: Python 3.14 compatibility issue with protobuf
- **Ollama is preferred**: Free local models, tested with qwen2.5-coder:1.5b
- **WebSocket for real-time**: All updates go through WebSocket
- **Dual plan storage**: JSON (structured) + Markdown (readable)
- **MCP for extensibility**: New tools added via MCP servers
- **Ralph loop pattern**: Autonomous execution with minimal user intervention

**9. Common Commands**:

```bash
# Run backend with auto-reload
cd backend && python -m app.main

# Check database
sqlite3 data/autocoder.db ".tables"

# Test LLM
curl -X POST http://localhost:8000/api/v1/llm/generate \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Hello", "model":"ollama:qwen2.5-coder:1.5b"}'

# List projects
curl http://localhost:8000/api/v1/projects/

# API documentation
# Open http://localhost:8000/docs
```

**10. Where to Find Help**:

- **Code comments**: Most files have detailed docstrings
- **Documentation**: `docs/` folder
- **API docs**: http://localhost:8000/docs (Swagger UI)
- **This file**: Comprehensive overview and next steps

---

## Summary

**AutoCoder is 50% complete!** 🎉

The foundation is solid:
- ✅ Backend infrastructure (FastAPI, SQLite, WebSocket)
- ✅ LLM integration (3 providers with intelligent routing)
- ✅ Agent system (6 specialized agents)
- ✅ Execution engine (autonomous Ralph loop)
- ✅ Planning system (generation, approval, storage)
- ✅ MCP framework (extensible tools)

What's needed for MVP:
- 📋 Git automation (Phase 7) - code persistence
- 📋 Web interface (Phase 9) - usability
- 📋 Security (Phase 11) - API key management
- 📋 Testing (Phase 12) - reliability

The system is well-architected, modular, and ready to continue. Each phase builds on the previous ones, and the code quality is high with good documentation.

**Next recommended step**: Implement Phase 7 (Git Automation) to enable code persistence, then Phase 9 (Web Interface) for better usability.

Good luck! 🚀
