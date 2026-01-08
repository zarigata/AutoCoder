# AutoCoder Docker Guide
**One-Click Containerized Deployment**

---

## 🎯 Overview

AutoCoder now runs in Docker containers with:
- ✅ **Isolated environment** - No conflicts with your system
- ✅ **One-click startup** - Just run `./start.sh`
- ✅ **Separate workspace** - Projects created outside AutoCoder directory
- ✅ **Easy cleanup** - Delete workspace folder to reset
- ✅ **No reinstalls** - Code stays clean, workspace is disposable

---

## 📁 New Directory Structure

```
Your System:
├── AutoCoder/                          # Application code (DON'T TOUCH)
│   ├── backend/                        # Backend application
│   ├── frontend/                       # Frontend application
│   ├── Dockerfile                      # Backend container config
│   ├── Dockerfile.frontend             # Frontend container config
│   ├── docker-compose.yml              # Multi-container orchestration
│   ├── start.sh                        # ⭐ ONE-CLICK STARTUP
│   ├── stop.sh                         # Stop all containers
│   └── .env                            # Configuration
│
│   # Backward compatibility
│   └── docker/                         # Legacy path with the same Docker files
│
└── ~/autocoder-workspace/              # Workspace (SAFE TO DELETE)
    ├── projects/                       # Generated projects go here
    │   ├── todo-api/                   # Example project
    │   ├── blog-app/                   # Example project
    │   └── ...
    ├── logs/                           # Execution logs
    ├── checkpoints/                    # Execution checkpoints
    ├── cache/                          # LLM response cache
    └── autocoder.db                    # Database
```

**Key Points**:
- **AutoCoder directory**: Application code - never modified during execution
- **Workspace directory**: All generated content - safe to delete anytime
- **Containers**: Isolated environments - can be destroyed and recreated
- **Docker config**: Root-level Dockerfile(s) and docker-compose.yml are the primary configs; `docker/` contains identical copies for users referencing the old path
- **Env template**: Root `.env.example` matches `config/.env.example` for convenient Docker setup

---

## 🚀 Quick Start

### 1. One-Click Startup

```bash
cd /run/media/zarigata/42A0B8BDA0B8B8AD/ARTIFICIAL-INTELIGENCE/AutoCoder

./start.sh
```

That's it! The script will:
1. ✅ Check Docker is installed
2. ✅ Create workspace directory
3. ✅ Build containers
4. ✅ Start all services
5. ✅ Wait for health checks
6. ✅ Open logs

### 2. Access the Application

- **Web UI**: http://localhost:5173
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Ollama** (if enabled): http://localhost:11434

### 3. Stop Everything

```bash
./stop.sh
```

Or:
```bash
docker-compose down
```

---

## 🐳 What's Running in Docker

### Services

1. **Backend Container** (`autocoder-backend`)
   - Python 3.11
   - FastAPI application
   - All agents and LLM integrations
   - Port: 8000

2. **Frontend Container** (`autocoder-frontend`)
   - Node.js 18 (build)
   - Nginx (serve)
   - React application
   - Port: 5173 (mapped to 80 in container)

3. **Ollama Container** (`autocoder-ollama`) - Optional
   - Local LLM server
   - Models: qwen2.5-coder, etc.
   - Port: 11434

### Volumes

- **Workspace**: `~/autocoder-workspace` → `/workspace` (in container)
- **Ollama Data**: Docker volume for model storage

---

## 🔧 Configuration

### Environment Variables

Edit `.env` file:

```bash
# Copy template (choose one)
cp .env.example .env              # Root template (mirrors config/.env.example)
# or keep config-based flow
cp config/.env.example config/.env

# Workspace (where projects are created)
WORKSPACE_ROOT=/workspace
PROJECTS_DIR=/workspace/projects

# Database
DATABASE_URL=sqlite:////workspace/autocoder.db

# API Keys
ANTHROPIC_API_KEY=sk-ant-xxx
GEMINI_API_KEY=xxx
OPENAI_API_KEY=sk-xxx

# Ollama (use service name in Docker)
OLLAMA_BASE_URL=http://ollama:11434
```

### Custom Workspace Location

```bash
# Set before starting
export WORKSPACE_PATH=/path/to/your/workspace
./start.sh
```

Or edit `docker-compose.yml`:

```yaml
volumes:
  - /path/to/your/workspace:/workspace
```

---

## 📊 Managing the Workspace

### View Generated Projects

```bash
ls ~/autocoder-workspace/projects/
```

### Clean Workspace (Reset Everything)

```bash
# ⚠️ This deletes all generated projects and data
rm -rf ~/autocoder-workspace/*
```

The AutoCoder application code is untouched!

### Backup Workspace

```bash
tar -czf autocoder-workspace-backup.tar.gz ~/autocoder-workspace/
```

### Restore Workspace

```bash
tar -xzf autocoder-workspace-backup.tar.gz -C ~/
```

---

## 🛠️ Docker Commands

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f ollama
```

### Restart Services

```bash
# All services
docker-compose restart

# Specific service
docker-compose restart backend
```

### Rebuild Containers

```bash
# After code changes
docker-compose up -d --build
```

### Check Status

```bash
docker-compose ps
```

### Execute Commands in Container

```bash
# Backend shell
docker-compose exec backend bash

# Run Python command
docker-compose exec backend python -c "print('Hello')"

# Run tests
docker-compose exec backend pytest tests/
```

---

## 🔍 Troubleshooting

### Backend Won't Start

```bash
# Check logs
docker-compose logs backend

# Common issues:
# - Missing .env file → Copy from .env.example
# - Port 8000 in use → Change PORT in .env
# - Permission issues → Check workspace directory permissions
```

### Frontend Won't Start

```bash
# Check logs
docker-compose logs frontend

# Common issues:
# - Port 5173 in use → Change port in docker-compose.yml
# - Build failed → Run: docker-compose build --no-cache frontend
```

### Ollama Not Working

```bash
# Check if running
docker-compose ps ollama

# Pull model
docker-compose exec ollama ollama pull qwen2.5-coder:1.5b

# Test connection
curl http://localhost:11434/api/tags
```

### Workspace Permission Issues

```bash
# Fix permissions
sudo chown -R $USER:$USER ~/autocoder-workspace/
chmod -R 755 ~/autocoder-workspace/
```

### Container Disk Space

```bash
# Clean up unused containers/images
docker system prune -a

# Remove all AutoCoder containers
docker-compose down -v
```

---

## 🎯 Development Workflow

### Local Development (Without Docker)

```bash
# Backend
cd backend
python -m app.main

# Frontend
cd frontend
npm run dev
```

### Docker Development (With Hot Reload)

Edit `docker-compose.yml` to mount source code:

```yaml
backend:
  volumes:
    - ./backend:/app
    - ~/autocoder-workspace:/workspace
```

Then:
```bash
docker-compose up -d
# Changes to backend code will auto-reload
```

---

## 🚀 Production Deployment

### Using Docker Compose

```bash
# Production mode
docker-compose -f docker-compose.prod.yml up -d
```

### Using Docker Swarm

```bash
docker stack deploy -c docker-compose.yml autocoder
```

### Using Kubernetes

```bash
kubectl apply -f k8s/
```

---

## 📋 Checklist

### First Time Setup
- [ ] Install Docker
- [ ] Install Docker Compose
- [ ] Copy `.env.example` to `.env`
- [ ] Add API keys to `.env`
- [ ] Run `./start.sh`
- [ ] Open http://localhost:5173
- [ ] Create test project

### Daily Usage
- [ ] Run `./start.sh`
- [ ] Create projects via web UI
- [ ] Projects appear in `~/autocoder-workspace/projects/`
- [ ] Run `./stop.sh` when done

### Cleanup
- [ ] Stop containers: `./stop.sh`
- [ ] Delete workspace: `rm -rf ~/autocoder-workspace/*`
- [ ] Remove containers: `docker-compose down -v`

---

## 🎉 Benefits of This Setup

### Before (Problems)
- ❌ Projects created in AutoCoder directory
- ❌ Files mixed with application code
- ❌ Hard to clean up
- ❌ Reinstall dependencies after cleanup
- ❌ System conflicts

### After (Solutions)
- ✅ Projects in separate workspace
- ✅ Application code never touched
- ✅ Easy cleanup: delete workspace folder
- ✅ No reinstalls needed
- ✅ Isolated containers
- ✅ One-click startup

---

## 📚 Additional Resources

- **Docker Documentation**: https://docs.docker.com/
- **Docker Compose**: https://docs.docker.com/compose/
- **AutoCoder Docs**: See `docs/` directory
- **Troubleshooting**: See `FINAL_TEST_REPORT.md`

---

**Ready to use!** Just run `./start.sh` and start coding autonomously! 🚀
