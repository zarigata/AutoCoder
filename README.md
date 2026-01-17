# AutoCoder V2.0 🚀

**Complete Agentic IDE - One Command, Full Power**

## Quick Start

```bash
python autocoder.py
```

Then open: **http://localhost:5123**

That's it! 🎉

## What You Get

### 🤖 Multiple Specialized Agents
- **Planner Agent** 🧠 - Creates execution plans and task breakdowns
- **Coder Agent** 💻 - Generates production-ready code
- **Tester Agent** 🧪 - Writes comprehensive test suites
- **Debugger Agent** 🐛 - Identifies and fixes bugs
- **Reviewer Agent** 👁️ - Reviews code quality and security

### ✨ Agent Creator
Create custom agents dynamically for specialized tasks. Use the UI or API to define new agents with custom prompts and behaviors.

### 🔄 Agentic Loop (Ralph Wiggum Style)
Autonomous iterative execution where agents continuously improve their work:
- Plan → Code → Verify → Iterate
- Self-improving execution
- Configurable max iterations
- Real-time progress tracking

### 💻 Hacker-Style IDE
Full-featured development environment:
- **File Explorer** - Browse and manage project files
- **Multi-Tab Editor** - Work on multiple files simultaneously
- **Agent Panel** - Monitor active agents in real-time
- **Session Tracking** - View all execution sessions
- **Tools Panel** - Enable/disable available tools
- **Integrated Terminal** - Run commands without leaving IDE
- **Output/Problems/Debug** - Comprehensive logging

### 🛠️ MCP Support
Tool management and execution:
- Web Search
- Terminal
- Browser Automation
- Git Operations
- Linting
- Test Runner

### 📁 Project Management
Create and organize coding projects with full workspace support.

## Features

✅ Single Python file - No complex setup  
✅ Hacker-style UI - Matrix green terminal aesthetic  
✅ Multiple agents - Specialized for different tasks  
✅ Agent creator - Build custom agents on the fly  
✅ Agentic loop - Iterative self-improving execution  
✅ Project management - Organize your work  
✅ Session tracking - Monitor all executions  
✅ MCP tools - Extensible tool system  
✅ Real-time updates - Live agent status  
✅ Ollama integration - Local LLM power  

## Requirements

- Python 3.9+
- Ollama running locally
- Dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### Basic Code Generation
1. Open http://localhost:5123
2. Type your task in the chat
3. Click EXECUTE
4. Get production-ready code

### Agentic Loop Mode
1. Select "AGENTIC LOOP" mode
2. Describe your task
3. Watch agents iteratively improve the solution
4. Get refined, verified code

### Create Custom Agent
Use the Agent Creator to build specialized agents for your specific needs.

### Create Projects
Type: `create project [name]` in chat or use the File Explorer panel.

## API Endpoints

- `GET /health` - System health and agent status
- `GET /api/agents/status` - List all agents
- `POST /api/agents/create` - Create custom agent
- `POST /api/sessions/master-execute` - Execute task
- `GET /api/loop/status` - Agentic loop status
- `POST /api/loop/stop` - Stop agentic loop
- `GET /api/projects/list` - List projects
- `POST /api/projects/create` - Create project

## Workspace Structure

```
AutoCoder/
├── autocoder.py          # Main application (everything in one file!)
├── index.html           # Hacker-style UI
├── styles.css           # Matrix green theme
├── app.js              # Frontend logic
├── workspace/          # Your projects go here
├── data/              # Application data
└── logs/              # Execution logs
```

## Troubleshooting

**Ollama not connecting?**
```bash
ollama serve
```

**Port already in use?**
Change port in `autocoder.py` (last line):
```python
uvicorn.run(app, host="0.0.0.0", port=5123)  # Change 5123
```

**UI not loading?**
Make sure `index.html`, `styles.css`, and `app.js` are in the same directory as `autocoder.py`.

## License

MIT

---

**Built with ❤️ - One file, infinite possibilities**
