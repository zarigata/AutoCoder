# AutoCoder V2.0 - Docker Setup Guide

This guide explains how to run AutoCoder entirely in Docker containers without installing anything on your PC (except Docker itself).

## Prerequisites

**ONLY Docker is required on your PC:**
- Docker Engine 20.10+
- Docker Compose 2.0+

**Nothing else needs to be installed on your PC!** All Python dependencies, Ollama, databases, etc. run inside containers.

## Quick Start

### 1. Start All Services

```bash
./docker-start.sh
```

This script will:
- Create necessary directories
- Start PostgreSQL, Redis, and Ollama containers
- Pull the Ollama model (qwen2.5-coder:7b)
- Start the frontend service
- Display access URLs

### 2. Access the Application

Open your browser to:
- **Main UI**: http://localhost:8000/enhanced_app.html
- **API Docs**: http://localhost:8000/docs

### 3. Create Your First Project

In the UI chat, type:
```
create project my-first-app
```

This will create a dedicated folder at `/workspace/projects/my-first-app_<timestamp>/` inside the container.

### 4. Generate Code

After creating a project, type your coding task:
```
Create a Python function to calculate fibonacci numbers
```

The AI will generate code and save it to your project folder.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Docker Containers                     │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │   Frontend   │  │   Ollama     │  │  PostgreSQL  │ │
│  │  (Port 8000) │  │ (Port 11434) │  │ (Port 5432)  │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
│                                                          │
│  ┌──────────────┐  ┌──────────────┐                    │
│  │    Redis     │  │   Backend    │                    │
│  │ (Port 6379)  │  │ (Port 8001)  │                    │
│  └──────────────┘  └──────────────┘                    │
│                                                          │
└─────────────────────────────────────────────────────────┘
         │                    │
         │                    │
    Host Volumes          Host Volumes
    ./workspace/          ./data/
    ./logs/
```

## Services

### Frontend (Demo Backend)
- **Port**: 8000
- **Purpose**: Serves the web UI and handles API requests
- **Features**: 
  - Real AI integration with Ollama
  - Project management
  - File operations
  - Code generation

### Ollama
- **Port**: 11434
- **Purpose**: Local LLM inference
- **Model**: qwen2.5-coder:7b (auto-downloaded)
- **Note**: First run will download ~4GB model

### PostgreSQL
- **Port**: 5432
- **Purpose**: Database for sessions and metadata
- **Credentials**: autocoder/autocoder

### Redis
- **Port**: 6379
- **Purpose**: Caching and session management

### Backend (Optional - Full Stack)
- **Port**: 8001
- **Purpose**: Full AutoCoder backend with all agents
- **Note**: Not started by default, use for advanced features

## Project Folder Structure

All generated projects are stored in isolated folders:

```
workspace/
└── projects/
    ├── my-app_20260115_103000/
    │   ├── main.py
    │   ├── utils.py
    │   └── tests/
    │       └── test_main.py
    ├── another-project_20260115_104500/
    │   └── app.js
    └── projects_metadata.json
```

**Key Features:**
- Each project gets its own timestamped folder
- Files never mix between projects
- Metadata tracked in JSON file
- Accessible from host at `./workspace/projects/`

## Common Commands

### Start Services
```bash
./docker-start.sh
```

### Stop All Services
```bash
docker compose down
```

### Stop and Remove All Data
```bash
docker compose down -v
```

### View Logs
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f frontend
docker compose logs -f ollama
```

### Restart a Service
```bash
docker compose restart frontend
```

### Access Container Shell
```bash
# Frontend container
docker compose exec frontend bash

# Ollama container
docker compose exec ollama bash
```

### Check Ollama Models
```bash
docker compose exec ollama ollama list
```

### Pull Different Ollama Model
```bash
docker compose exec ollama ollama pull codellama:7b
```

## Troubleshooting

### Ollama Not Responding
```bash
# Check if Ollama is running
docker compose ps ollama

# Check Ollama logs
docker compose logs ollama

# Restart Ollama
docker compose restart ollama
```

### Frontend Can't Connect to Ollama
```bash
# Check network connectivity
docker compose exec frontend curl http://ollama:11434/api/tags

# Should return list of models
```

### Port Already in Use
If port 8000 is already in use, edit `docker compose.yml`:
```yaml
frontend:
  ports:
    - "8080:8000"  # Change 8000 to any free port
```

### Out of Disk Space
```bash
# Clean up Docker
docker system prune -a

# Remove old Ollama models
docker compose exec ollama ollama rm <model-name>
```

### Permission Issues with Workspace
```bash
# Fix permissions
chmod -R 777 workspace/
```

## Advanced Configuration

### Use GPU for Ollama (NVIDIA)

Uncomment in `docker compose.yml`:
```yaml
ollama:
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: all
            capabilities: [gpu]
```

### Change Ollama Model

Edit `docker compose.yml`:
```yaml
backend:
  environment:
    - OLLAMA_DEFAULT_MODEL=codellama:13b
```

Then pull the model:
```bash
docker compose exec ollama ollama pull codellama:13b
```

### Enable Full Backend

```bash
docker compose up -d backend
```

Access at: http://localhost:8001

## Testing with Chrome DevTools

Once the frontend is running, you can test all features:

1. Open http://localhost:8000/enhanced_app.html
2. Open Chrome DevTools (F12)
3. Test features:
   - Create project
   - Generate code
   - View agent activity
   - Check sessions
   - Monitor network requests

## Data Persistence

Data is persisted in Docker volumes and host directories:

- **Ollama models**: `ollama_data` volume
- **PostgreSQL data**: `postgres_data` volume
- **Redis data**: `redis_data` volume
- **Generated projects**: `./workspace/` (host directory)
- **Logs**: `./logs/` (host directory)

## Updating

```bash
# Pull latest changes
git pull

# Rebuild containers
docker compose build --no-cache

# Restart services
./docker-start.sh
```

## Uninstall

```bash
# Stop and remove everything
docker compose down -v

# Remove images
docker rmi autocoder-frontend autocoder-backend

# Remove workspace (optional)
rm -rf workspace/ data/ logs/
```

## Support

- Check logs: `docker compose logs -f`
- Verify services: `docker compose ps`
- Test connectivity: `docker compose exec frontend curl http://ollama:11434`

---

**Remember**: Everything runs in Docker. Nothing is installed on your PC except Docker itself!
