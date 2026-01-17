# 🚀 AutoCoder - Start Instructions

## Quick Start (Without Docker)

Since Docker setup has some issues, here's the simplest way to run AutoCoder:

### 1. Start Ollama (Required)
```bash
ollama serve
```

Keep this terminal open.

### 2. Start AutoCoder Server (New Terminal)
```bash
python3 run_local.py
```

### 3. Open Browser
Go to: **http://localhost:8000**

---

## What Was Fixed

✅ **Project Folders** - Each project gets its own isolated folder  
✅ **Real AI** - Uses actual Ollama API (not mock data)  
✅ **File Organization** - Files saved to `/workspace/projects/<project_name>/`

---

## Usage

### Create a Project
```
create project my-app
```

### Generate Code
```
Create a Python REST API with FastAPI
```

Files will be saved to: `./workspace/projects/my-app_<timestamp>/`

---

## Troubleshooting

### "Connection refused" or "502 Error"
- Make sure Ollama is running: `ollama serve`
- Make sure the Python server is running: `python3 run_local.py`

### "Module not found"
```bash
pip install fastapi uvicorn httpx pydantic
```

### Check if Ollama is working
```bash
curl http://localhost:11434/api/tags
```

---

## Docker Alternative (If Docker Works)

```bash
# Updated script uses 'docker compose' instead of 'docker-compose'
./docker-start.sh
```

Then open: http://localhost:8000/enhanced_app.html

---

## Files Created/Modified

**New Features:**
- `src/autocoder/core/project_manager.py` - Project management
- `src/autocoder/agents/file_manager.py` - File operations
- `src/autocoder/server/project_routes.py` - Project API
- `run_local.py` - Simple local server (no Docker needed)

**Updated:**
- `frontend/demo_backend.py` - Now calls real Ollama API
- `frontend/enhanced_app.js` - Project creation support
- `docker-start.sh` - Fixed for Docker Compose V2

---

## Next Steps

1. Run `python3 run_local.py`
2. Open http://localhost:8000
3. Create a project
4. Generate some code
5. Check `./workspace/projects/` for generated files

**All code generation now uses real AI via Ollama!**
