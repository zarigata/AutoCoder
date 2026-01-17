# Docker-Based Devin-Style Execution Environment

## Overview

This system provides a **Devin-like isolated execution environment** using Docker containers, with enhanced file management and a decisive agent loop that continuously executes until all files are verified and operational.

## Key Features

### 🐳 Docker Containerization
- **Isolated Environments**: Each project runs in its own Docker container
- **Language Support**: Python, Node.js, Go, Rust, Java
- **UI Preview**: Expose ports for web application previews
- **Terminal Access**: Execute commands directly in containers
- **Auto-Detection**: Automatically detects and runs tests

### 📁 Enhanced File Manager
- **Project Isolation**: Each project has its own workspace directory
- **File Verification**: Checksums and integrity verification for all files
- **Metadata Tracking**: Complete file history and status tracking
- **Structure Templates**: Auto-generates project structure based on language
- **Real-time Status**: Track which files are created, verified, or failed

### 🔄 Decisive Agent Loop
- **Continuous Execution**: Keeps iterating until all tasks are verified
- **Smart Planning**: Breaks down tasks into file creation steps
- **Verification System**: Validates every file created
- **Auto-Retry**: Retries failed tasks up to 3 times
- **Progress Tracking**: Real-time monitoring of loop status
- **Small LLM Optimized**: Designed to work with small, efficient LLMs

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         User Interface                       │
│  (Enhanced UI with Docker status, workspace, loop progress) │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                    Integrated API Layer                      │
│         (Unified endpoints for all components)               │
└───────┬─────────────┬─────────────┬─────────────────────────┘
        │             │             │
        ▼             ▼             ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────────────────┐
│   Docker     │ │   Enhanced   │ │   Decisive Agent Loop    │
│   Manager    │ │   File Mgr   │ │  (Planning & Execution)  │
└──────────────┘ └──────────────┘ └──────────────────────────┘
        │             │                      │
        ▼             ▼                      ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────────────────┐
│  Container   │ │  Workspace   │ │    LLM (Small Models)    │
│  (Isolated)  │ │  (Files)     │ │  (Qwen, Gemma, etc.)     │
└──────────────┘ └──────────────┘ └──────────────────────────┘
```

## How It Works

### 1. Project Creation

```python
# Create project with Docker container
POST /api/v2/projects/create
{
    "name": "my-app",
    "language": "python",
    "enable_docker": true,
    "enable_ui_preview": true
}
```

**What happens:**
- Creates isolated workspace directory
- Generates project structure (src/, tests/, docs/)
- Builds Docker image with language-specific dependencies
- Starts container with volume mount to workspace
- Exposes ports for UI preview (if enabled)

### 2. Decisive Loop Execution

```python
# Start decisive loop
POST /api/v2/loop/start
{
    "project_id": "uuid",
    "task_description": "Create a web scraper with tests",
    "use_decisive_loop": true,
    "max_iterations": 50
}
```

**Loop Process:**

1. **Planning Phase**
   - LLM breaks down task into file creation tasks
   - Each task specifies 1-3 related files
   - Dependencies between tasks are identified

2. **Execution Phase** (Iterative)
   ```
   For each iteration (max 50):
     1. Get pending tasks
     2. For each task:
        a. Generate code using LLM
        b. Create files in workspace
        c. Verify files exist and have content
        d. Run tests if available
        e. Mark as VERIFIED or retry
     3. Check if all tasks verified
     4. If yes → COMPLETE
     5. If failures > max → FAIL
     6. Otherwise → next iteration
   ```

3. **Verification Phase**
   - Check all files exist
   - Verify checksums match
   - Run tests in Docker container
   - Validate project integrity

### 3. File Management

**File Creation with Verification:**
```python
POST /api/v2/files/create
{
    "project_id": "uuid",
    "files": [
        {
            "path": "src/main.py",
            "content": "def main():\n    print('Hello')"
        }
    ]
}
```

**Response:**
```json
{
    "success": true,
    "created": [
        {
            "relative_path": "src/main.py",
            "size": 42,
            "status": "verified",
            "checksum": "abc123..."
        }
    ],
    "verified_count": 1,
    "total": 1
}
```

### 4. Docker Container Operations

**Execute Command:**
```python
POST /api/v2/docker/execute
{
    "project_id": "uuid",
    "command": "python src/main.py",
    "timeout": 30
}
```

**Run Tests:**
```python
POST /api/v2/docker/run-tests/{project_id}
```

**Start UI Preview:**
```python
POST /api/v2/docker/start-preview/{project_id}
# Returns: { "preview_url": "http://localhost:8001" }
```

## Decisive Loop Algorithm

The decisive loop is designed to work like Claude/Cursor but optimized for small LLMs:

```python
class DecisiveAgentLoop:
    """
    Key Principles:
    1. Keep iterating until ALL files verified
    2. Each iteration processes up to 3 tasks
    3. Immediate verification after creation
    4. Auto-retry failed tasks (max 3 attempts)
    5. Stop on: completion, max iterations, or too many failures
    """
    
    async def start_loop(self, project_id, user_request, llm_func):
        # Phase 1: Planning
        plan = await create_plan(user_request)
        tasks = parse_plan_to_tasks(plan)
        
        # Phase 2: Execution Loop
        while iteration < max_iterations:
            pending_tasks = get_pending_tasks()
            
            if not pending_tasks:
                if verify_all_tasks():
                    return SUCCESS
                else:
                    reset_failed_tasks()
            
            for task in pending_tasks[:3]:
                # Generate code
                code = await llm_func(task.description)
                
                # Create files
                result = file_manager.create_files(code)
                
                # Immediate verification
                if verify_task(task):
                    task.status = VERIFIED
                else:
                    task.attempts += 1
                    if task.attempts >= 3:
                        task.status = FAILED
                    else:
                        task.status = PENDING  # Retry
            
            iteration += 1
        
        return FAILED if not all_verified else SUCCESS
```

## UI Integration

### Workspace Panel
Shows:
- Project name and language
- File count, test status, UI availability
- Docker container status (running/stopped)
- Preview URL if available
- Quick actions (Open Folder, Terminal, Preview)

### Loop Progress Panel
Shows:
- Current iteration (e.g., 5/50)
- Tasks completed vs total
- Files created and verified
- Real-time status updates
- Stop button during execution

### File Tree
Shows:
- All project files with status icons
  - ✓ Verified (green)
  - ✗ Failed (red)
  - ○ Pending (gray)
- File sizes
- Click to open in editor

## Configuration

### Docker Images

Default images by language:
- **Python**: `python:3.11-slim` + pytest, black, fastapi
- **Node.js**: `node:18-alpine` + typescript, jest, eslint
- **Go**: `golang:1.21-alpine`
- **Rust**: `rust:1.75-alpine`
- **Java**: `openjdk:17-slim`

### Loop Settings

```python
max_iterations = 50        # Maximum loop iterations
max_failures = 5           # Stop after 5 consecutive failures
max_task_attempts = 3      # Retry each task up to 3 times
tasks_per_iteration = 3    # Process 3 tasks per iteration
```

### Port Allocation

- Base port: 8000
- UI preview: 3000 (mapped to host)
- Additional services: 8080 (mapped to host)
- Auto-increments for multiple projects

## Advantages Over Traditional Systems

### vs. Traditional File Creation
- **Old**: Agent outputs code in chat, user copies to files
- **New**: Agent creates actual files, verified immediately

### vs. Single-Shot Execution
- **Old**: One attempt, if it fails, start over
- **New**: Keeps trying until success or max iterations

### vs. Manual Docker Setup
- **Old**: User manually creates Dockerfile, builds, runs
- **New**: Automatic Docker setup per project

### vs. No Verification
- **Old**: Assume files created correctly
- **New**: Checksum verification, test execution, integrity checks

## Example Workflow

```javascript
// 1. Create project
const project = await enhancedUI.createProject(
    "web-scraper",
    "python",
    true,  // enable Docker
    false  // no UI preview needed
);

// 2. Start decisive loop
await enhancedUI.startDecisiveLoop(
    project.project_id,
    "Create a web scraper that extracts product prices from Amazon"
);

// Loop automatically:
// - Plans tasks (main scraper, tests, requirements.txt)
// - Creates files iteratively
// - Verifies each file
// - Runs tests in Docker
// - Retries failures
// - Completes when all verified

// 3. Monitor progress in UI
// - See iteration count
// - Watch files being created
// - View verification status
// - Check test results

// 4. Access results
// - Files in workspace/web-scraper/
// - Running in Docker container
// - Tests passing
// - Ready to use
```

## API Endpoints Summary

### Projects
- `POST /api/v2/projects/create` - Create project with Docker
- `GET /api/v2/projects/list` - List all projects
- `GET /api/v2/projects/{id}` - Get project details
- `DELETE /api/v2/projects/{id}` - Delete project

### Files
- `POST /api/v2/files/create` - Create files with verification
- `GET /api/v2/files/list/{id}` - List project files
- `GET /api/v2/files/read/{id}/{path}` - Read file content
- `POST /api/v2/files/verify/{id}` - Verify project integrity

### Docker
- `POST /api/v2/docker/execute` - Execute command in container
- `POST /api/v2/docker/run-tests/{id}` - Run tests
- `POST /api/v2/docker/start-preview/{id}` - Start UI preview
- `GET /api/v2/docker/logs/{id}` - Get container logs
- `GET /api/v2/docker/status` - Check Docker availability

### Loop
- `POST /api/v2/loop/start` - Start decisive loop
- `GET /api/v2/loop/status/{id}` - Get loop status
- `DELETE /api/v2/loop/stop/{id}` - Stop loop

### System
- `GET /api/v2/system/status` - Overall system status

## Requirements

```bash
# Python packages
pip install fastapi uvicorn docker pydantic

# System requirements
- Docker installed and running
- Python 3.11+
- Sufficient disk space for containers
```

## Usage

```bash
# Start the system
python autocoder.py

# Access UI
http://localhost:5123

# The system will:
# 1. Initialize Docker manager
# 2. Initialize enhanced file manager
# 3. Start API server
# 4. Serve UI with enhanced components
```

## Troubleshooting

### Docker not available
- Check Docker daemon is running: `docker ps`
- System falls back to local execution without containers

### Files not verified
- Check workspace permissions
- Verify file content is not empty
- Check Docker container logs

### Loop not completing
- Check max_iterations setting
- Review task failures in loop status
- Verify LLM is generating valid JSON

## Future Enhancements

- [ ] Multi-container orchestration (docker-compose)
- [ ] GPU support for ML projects
- [ ] Network isolation between projects
- [ ] Snapshot/restore container states
- [ ] Collaborative multi-agent execution
- [ ] Real-time code streaming to UI
- [ ] Integrated debugger in containers
