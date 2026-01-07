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
- **Git Automation**: Auto-commit and optional auto-push to GitHub
- **Web Research**: Automatic learning from web when knowledge gaps detected
- **Dual Interface**: Web GUI and CLI for full control
- **Real-time Updates**: WebSocket-based live progress monitoring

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
cd backend
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create `.env` file from example:
```bash
cp ../.env.example ../.env
```

5. Edit `.env` and add your API keys:
```bash
ANTHROPIC_API_KEY=your_key_here
GOOGLE_API_KEY=your_key_here
```

### Frontend Setup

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
