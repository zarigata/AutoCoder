# AutoCoder - Autonomous Code Agent System

An autonomous code agent system that can develop simple to medium complexity projects independently, running for hours or days with minimal user intervention.

## Overview

AutoCoder uses multiple LLM providers (Claude, Gemini, Ollama), MCP servers for tool integration, and provides both web GUI and CLI interfaces for managing autonomous code development projects.

## Features

- **Autonomous Execution**: Runs for hours/days with minimal user intervention
- **Multi-LLM Orchestration**: Intelligent routing between Claude, Gemini, and Ollama models
- **Planning System**: Generates detailed project plans with user approval
- **Specialized Agents**: Planning, coding, testing, debugging, research, and aftermath agents
- **MCP Integration**: Extensible tool integration via Model Context Protocol
  - **7 Built-in MCP Servers**: Database, API Testing, Code Analysis, Package Management, File System, Terminal, Chrome Analyzer
  - **4,200+ lines of production-ready MCP code**
  - **Sandboxed execution** with security validation
- **Git Automation**: Auto-commit and optional auto-push to GitHub
- **Web Research**: Automatic learning from web when knowledge gaps detected
- **Dual Interface**: Web GUI and CLI for full control
- **Real-time Updates**: WebSocket-based live progress monitoring
- **Comprehensive Testing**: 463+ lines of pytest tests for all components

## MCP Servers

AutoCoder includes 7 comprehensive MCP (Model Context Protocol) servers providing powerful tool capabilities:

### 1. Database Manager MCP (698 lines)
- **Databases**: PostgreSQL, MySQL, SQLite, MongoDB
- **Operations**: Connect, query, migrations, schema inspection, backup/restore
- **Security**: Parameterized queries, SQL injection prevention, connection validation

### 2. API Testing MCP (721 lines)
- **Methods**: GET, POST, PUT, DELETE, PATCH, HEAD, OPTIONS
- **Features**: Response validation, performance testing, test generation
- **Auth**: Basic, Bearer token, API key authentication
- **Tools**: URL validation, timeout limits, comprehensive error handling

### 3. Code Analysis MCP (811 lines)
- **Linting**: Pylint, Flake8 (Python), ESLint (JavaScript/TypeScript)
- **Formatting**: Black (Python), Prettier (JavaScript/TypeScript)
- **Analysis**: Cyclomatic complexity, code smell detection
- **Security**: Bandit security scanning for Python
- **Sandboxing**: Path validation prevents unauthorized access

### 4. Package Manager MCP (674 lines)
- **Managers**: npm, yarn, pnpm, pip, poetry, cargo, go
- **Operations**: Install, uninstall, update, audit, list packages
- **Security**: Vulnerability scanning, package verification
- **Features**: Dependency resolution, version management

### 5. File System MCP (542 lines)
- **Operations**: Read, write, copy, move, delete files and directories
- **Features**: File search, metadata, hashing (MD5, SHA256)
- **Security**: Workspace sandboxing, path validation, size limits (100MB)
- **Patterns**: Glob pattern support for flexible file matching

### 6. Terminal MCP (596 lines)
- **Shells**: bash, sh, zsh
- **Features**: Command execution, script running, process management
- **Security**: Command validation, blocked dangerous commands, sandboxing
- **Tools**: Environment variables, command history, timeout enforcement

### 7. Chrome Analyzer MCP
- **Features**: Chrome process monitoring, health checking, browser state analysis
- **Platform**: Cross-platform support (Windows, macOS, Linux)

## Technology Stack

### Backend
- Python 3.10+
- FastAPI (async)
- SQLAlchemy with async SQLite
- WebSockets for real-time communication

### Frontend
- React 18
- TypeScript
- Vite
- Zustand for state management

### LLM Providers
- Claude API (Anthropic)
- Gemini API (Google)
- Ollama (local models: deepseek-coder, codellama, qwen2.5-coder, starcoder2)

## Installation

### Prerequisites
- Python 3.10 or higher
- Node.js 18+ and npm
- Ollama (optional, for local models)

### Backend Setup

1. Navigate to backend directory:

```bash
# Clone repository
git clone <repository-url>
cd AutoCoder

# Run intelligent setup
./scripts/setup.sh
```

The setup script will:
1. ✅ Check prerequisites (Docker, Docker Compose)
2. ✅ Install Ollama (optional, for local LLM)
3. ✅ Download AI models
4. ✅ Configure API keys interactively
5. ✅ Set up workspace directory
6. ✅ Generate configuration

---

## 🎯 Usage

### Start Services

```bash
./scripts/start.sh
```

### Access AutoCoder

- **Web UI**: http://localhost:5173
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

### Create Your First Project

1. Open http://localhost:5173
2. Click "Create Project"
3. Enter project details:
   - **Name**: "My Todo API"
   - **Description**: "Simple REST API for todos"
   - **Requirements**: "Build a FastAPI todo API with SQLite..."
4. Click "Create"
5. Watch AutoCoder generate your project!

### Stop Services

```bash
./scripts/stop.sh
```

### Clean Workspace

```bash
# Delete all generated projects (safe - app code untouched)
rm -rf ~/autocoder-workspace/*
```

---

## 📁 Project Structure

```
AutoCoder/
├── backend/              # Backend application
│   ├── app/             # Main application code
│   │   ├── agents/      # AI agents (Planning, Coding, Testing, etc.)
│   │   ├── api/         # FastAPI routes
│   │   ├── core/        # Core engine (execution, tasks)
│   │   ├── llm/         # LLM integrations (Ollama, Claude, Gemini)
│   │   ├── git/         # Git automation
│   │   ├── research/    # Web research module
│   │   └── security/    # Secrets management
│   └── tests/           # Test suite
│
├── frontend/            # React frontend
│   └── src/
│       ├── components/  # UI components (TaskTree, LogViewer, etc.)
│       ├── store/       # State management (Zustand)
│       └── hooks/       # Custom hooks (WebSocket)
│
├── scripts/             # Utility scripts
│   ├── setup.sh        # Intelligent setup
│   ├── start.sh        # Start services
│   ├── stop.sh         # Stop services
│   └── test.py         # Run tests
│
├── docker/              # Docker configuration
│   ├── backend.Dockerfile
│   ├── frontend.Dockerfile
│   ├── docker-compose.yml
│   └── nginx.conf
│
├── config/              # Configuration
│   └── .env.example    # Environment template
│
└── docs/                # Documentation
    ├── guides/          # User guides
    ├── architecture/    # Architecture docs
    └── reports/         # Test reports
```

### Workspace Structure

```
~/autocoder-workspace/   # Separate from app (safe to delete)
├── projects/           # Generated projects
│   ├── todo-api/
│   ├── blog-app/
│   └── ...
├── logs/               # Execution logs
├── checkpoints/        # Execution checkpoints
├── cache/              # LLM response cache
└── autocoder.db        # Database
```

---

## ⚙️ Configuration

### Environment Variables

Edit `config/.env`:

```bash
# LLM Providers
ANTHROPIC_API_KEY=sk-ant-xxx        # Claude
GOOGLE_API_KEY=xxx                   # Gemini
OLLAMA_BASE_URL=http://localhost:11434  # Ollama

# Workspace
WORKSPACE_ROOT=~/autocoder-workspace

# Server
API_PORT=8000
FRONTEND_URL=http://localhost:5173
```

> Tip: Root-level Dockerfile(s) and `docker-compose.yml` mirror the legacy `docker/` copies and are the primary configs. For Docker workflows you can copy the root `.env.example` to `.env` (same contents as `config/.env.example`) and run `docker-compose up`.

### LLM Provider Setup

#### Ollama (Local, Free)
```bash
# Install
curl -fsSL https://ollama.com/install.sh | sh

# Download model
ollama pull qwen2.5-coder:1.5b

# Start
ollama serve
```

#### Claude (Anthropic)
1. Get API key: https://console.anthropic.com/
2. Add to `config/.env`: `ANTHROPIC_API_KEY=sk-ant-xxx`

#### Gemini (Google)
1. Get API key: https://makersuite.google.com/app/apikey
2. Add to `config/.env`: `GOOGLE_API_KEY=xxx`

---

## 📚 Documentation

- **[Setup Guide](docs/guides/SETUP_GUIDE.md)** - Detailed setup instructions
- **[Docker Guide](docs/guides/DOCKER_GUIDE.md)** - Docker usage and troubleshooting
- **[Architecture](docs/architecture/PLANNING.md)** - System architecture
- **[Test Reports](docs/reports/)** - Testing documentation

---

## 🛠️ Development

### Local Development (Without Docker)

```bash
# Backend
cd backend
pip install -r requirements.txt
1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

## Running the Application

### Development Mode

1. Start the backend server:
```bash
cd backend
python -m app.main
```

The API will be available at `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

2. Start the frontend (in a new terminal):
```bash
cd frontend
npm run dev
```

The web interface will be available at `http://localhost:5173`

### Using Ollama (Optional)

1. Install Ollama from https://ollama.ai

2. Pull desired models:
```bash
ollama pull deepseek-coder
ollama pull codellama
ollama pull qwen2.5-coder
ollama pull starcoder2
```

3. Ollama runs on `http://localhost:11434` by default

## Project Structure

```
AutoCoder/
├── backend/          # Python FastAPI backend
│   ├── app/
│   │   ├── agents/   # Specialized agents
│   │   ├── api/      # API endpoints
│   │   ├── core/     # Core logic (execution engine, task manager)
│   │   ├── llm/      # LLM abstraction and routing
│   │   ├── mcp/      # MCP server framework
│   │   └── storage/  # Database models
├── frontend/         # React TypeScript frontend
│   └── src/
│       ├── components/
│       ├── hooks/
│       └── store/
├── cli/              # CLI interface
├── data/             # SQLite database and project data
└── docs/             # Documentation
```

## Usage

### Creating a Project (CLI - Coming in Phase 10)

```bash
autocoder create --name "My App" --requirements "Build a REST API for user management"
```

### Using the Web GUI

1. Open http://localhost:5173
2. Create a new project
3. Review and approve the generated plan
4. Start autonomous execution
5. Monitor progress in real-time
6. Intervene only when needed

## Development Phases

- ✅ **Phase 1**: Foundation (Backend, Frontend, Database, WebSocket) - COMPLETE
- ✅ **Phase 2**: LLM Integration (Claude, Gemini, Ollama) - COMPLETE
- ✅ **Phase 3**: Agent System (6 specialized agents + orchestrator) - COMPLETE
- ✅ **Phase 4**: Execution Engine (Ralph loop, Task Manager, Checkpoints) - COMPLETE
- ✅ **Phase 5**: Planning System (Plan storage, API, PlanViewer UI) - COMPLETE
- ✅ **Phase 6**: MCP Framework (Model Context Protocol, Chrome Analyzer) - COMPLETE
- 📋 **Phase 7**: Git Automation
- 📋 **Phase 8**: Web Research (Enhanced)
- 📋 **Phase 9**: Web Interface
- 📋 **Phase 10**: CLI Interface
- 📋 **Phase 11**: Security & Secrets
- 📋 **Phase 12**: Testing & Polish

### Current Status
- **Total Code**: ~17,500+ lines
- **Phases Complete**: 6 of 12 (50%)
- **Agents**: 6 specialized agents (Planning, Coding, Testing, Debugging, Research, Aftermath)
- **Execution Engine**: Autonomous Ralph loop with checkpoint recovery
- **Planning System**: Plan generation, storage (JSON + Markdown), approval workflow
- **MCP Framework**: Extensible tool system with Chrome Analyzer (5 tools)
- **LLM Support**: Claude, Gemini, Ollama with intelligent routing
- **Cost Optimization**: Prefers free local Ollama models (tested with qwen2.5-coder)
- **Task Management**: Dependency tracking with cycle detection
- **Frontend**: PlanViewer component for visualizing plans

## GitHub Repository Setup

To push this project to GitHub:

1. Create a new repository on GitHub named "Automacode"
2. Add the remote and push:

```bash
git remote add origin https://github.com/YOUR_USERNAME/Automacode.git
git push -u origin main
```

Or if you have GitHub CLI installed:

```bash
gh repo create Automacode --public --source=. --remote=origin
git push -u origin main
```

## Contributing

This is a personal project. Contributions, issues, and feature requests are welcome!

## License

MIT

## Acknowledgments

- Inspired by the Ralph Wiggum technique for autonomous loops
- Uses Model Context Protocol (MCP) for extensible tool integration
- Built with FastAPI, React, and modern LLM providers
