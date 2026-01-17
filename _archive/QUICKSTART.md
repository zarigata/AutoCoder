# AutoCoder V2.0 - Quick Start Guide

Get up and running with AutoCoder in 5 minutes!

## 🚀 Installation

### Option 1: Direct Installation (Recommended)

**Linux/macOS:**
```bash
# Clone the repository
git clone https://github.com/autocoder/autocoder.git
cd autocoder

# Run installation script
chmod +x install.sh
./install.sh

# Add to PATH (if not already done)
export PATH="${HOME}/.local/bin:${PATH}"
```

**Windows:**
```powershell
# Clone the repository
git clone https://github.com/autocoder/autocoder.git
cd autocoder

# Run installation script
.\install.ps1
```

### Option 2: Docker

```bash
# Clone repository
git clone https://github.com/autocoder/autocoder.git
cd autocoder

# Start all services
docker-compose up -d

# Check status
docker-compose ps
```

### Option 3: From PyPI (when published)

```bash
pip install autocoder
playwright install chromium
```

## 📋 Prerequisites

### Required
- **Python 3.9+**: Check with `python --version`
- **Ollama**: Install from https://ollama.ai

### Optional
- **Docker**: For containerized deployment
- **PostgreSQL**: For production RAG (pgvector)
- **Redis**: For caching

## ⚙️ Initial Setup

### 1. Install Ollama

**Linux/macOS:**
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

**Windows:**
Download from https://ollama.ai/download

### 2. Pull a Small LLM Model

```bash
# Start Ollama server
ollama serve

# In another terminal, pull a model (choose one)
ollama pull qwen2.5-coder:7b      # Recommended: Best for coding
ollama pull deepseek-coder:6.7b   # Alternative: Good performance
ollama pull codellama:7b          # Alternative: Meta's model
```

### 3. Configure AutoCoder

```bash
# Copy example config
cp .env.example .env

# Edit configuration (optional)
nano .env  # or use your favorite editor
```

**Minimal configuration** (works out of the box):
```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_DEFAULT_MODEL=qwen2.5-coder:7b
RAG_ENABLED=true
```

**With cloud LLMs** (optional, for complex tasks):
```env
# Claude (Anthropic)
ANTHROPIC_API_KEY=your-api-key-here

# Gemini (Google)
GOOGLE_API_KEY=your-api-key-here

# OpenAI
OPENAI_API_KEY=your-api-key-here
```

### 4. Run Setup Wizard

```bash
autocoder setup
```

## 🎯 First Tasks

### Generate Code

```bash
# Simple example
autocoder generate "Create a hello world function in Python"

# More complex
autocoder generate "Create a REST API with FastAPI that has user authentication"

# With output directory
autocoder generate "Build a React todo app" --output ./my-app
```

### Fix Bugs

```bash
# From error message
autocoder fix --error "TypeError: unsupported operand type(s)"

# From file
autocoder fix --file buggy_code.py --error "Division by zero"
```

### Generate Tests

```bash
# Generate tests for a file
autocoder test myfile.py --generate

# Run existing tests
autocoder test myfile.py
```

### Index Documentation

```bash
# Index local documentation
autocoder index ./docs --recursive

# Index specific files
autocoder index README.md API.md
```

### Check System Status

```bash
autocoder status
```

## 🌐 Using the Web UI

### Start the Backend Server

```bash
# Option 1: Direct
autocoder-server

# Option 2: With custom port
uvicorn autocoder.server.main:app --host 0.0.0.0 --port 8000

# Option 3: Docker
docker-compose up backend
```

### Access the API

The API will be available at:
- **API**: http://localhost:8000
- **Docs**: http://localhost:8000/docs
- **Health**: http://localhost:8000/health

### Example API Usage

```python
import httpx
import asyncio

async def main():
    async with httpx.AsyncClient() as client:
        # Generate code
        response = await client.post(
            "http://localhost:8000/api/tasks",
            json={
                "description": "Create a Python function to calculate fibonacci",
                "auto_plan": True
            }
        )
        result = response.json()
        print(result)

asyncio.run(main())
```

## 🐳 Docker Usage

### Start All Services

```bash
docker-compose up -d
```

This starts:
- PostgreSQL (with pgvector)
- Redis
- Ollama
- AutoCoder Backend
- Prometheus
- Grafana

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
```

### Stop Services

```bash
docker-compose down
```

## 📚 Common Use Cases

### 1. Build a Web App

```bash
autocoder generate "Create a FastAPI backend with:
- User authentication (JWT)
- CRUD operations for tasks
- PostgreSQL database
- API documentation"
```

### 2. Add Tests to Existing Code

```bash
autocoder test src/myapp.py --generate
```

### 3. Debug an Error

```bash
autocoder fix --file src/app.py --error "AttributeError: 'NoneType' object has no attribute 'id'"
```

### 4. Learn a New Framework

```bash
# Index documentation
autocoder index https://fastapi.tiangolo.com

# Then generate code with that knowledge
autocoder generate "Create a FastAPI app with WebSocket support"
```

## ⚙️ Configuration Tips

### Use Local Models First (Cost-Optimized)

```env
LLM_ROUTING_STRATEGY=cost_optimized
LLM_LOCAL_FIRST=true
LLM_FALLBACK_ENABLED=true
```

This will:
1. Try local Ollama models first (free)
2. Fall back to cloud models for complex tasks
3. Automatically retry on failures

### Enable RAG for Better Results

```env
RAG_ENABLED=true
RAG_VECTOR_DB=chromadb  # or faiss, pgvector
RAG_TOP_K=5
```

### Parallel Agent Execution

```env
AGENT_PARALLEL_EXECUTION=true
AGENT_MAX_PARALLEL=3
```

## 🔧 Troubleshooting

### Ollama Connection Issues

```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama if not running
ollama serve
```

### Model Not Found

```bash
# List available models
ollama list

# Pull missing model
ollama pull qwen2.5-coder:7b
```

### Python Import Errors

```bash
# Reinstall dependencies
pip install -e ".[dev]"

# Or use the installation script again
./install.sh
```

### Permission Denied on Scripts

```bash
chmod +x install.sh
chmod +x ~/.local/bin/autocoder
```

## 📖 Next Steps

1. **Read the full documentation**: See [README.md](README.md)
2. **Explore examples**: Check the `examples/` directory
3. **Join the community**: https://discord.gg/autocoder
4. **Contribute**: See [CONTRIBUTING.md](CONTRIBUTING.md)

## 💡 Pro Tips

1. **Start small**: Test with simple tasks before complex ones
2. **Use RAG**: Index relevant documentation for better results
3. **Streaming**: Enable streaming for real-time feedback
4. **Cost tracking**: Monitor LLM costs with `COST_TRACKING_ENABLED=true`
5. **Experiment**: Try different models and routing strategies

## 🆘 Getting Help

- **Documentation**: https://docs.autocoder.dev
- **GitHub Issues**: https://github.com/autocoder/autocoder/issues
- **Discord**: https://discord.gg/autocoder
- **Email**: support@autocoder.dev

---

**Happy Coding with AutoCoder! 🚀**
