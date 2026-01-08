# AutoCoder Setup Guide

Complete guide to setting up AutoCoder for the first time.

---

## 🎯 Overview

AutoCoder provides an intelligent setup script that guides you through:
1. Installing prerequisites (Docker, Ollama)
2. Configuring LLM providers
3. Setting up workspace
4. Generating configuration

---

## 📋 Prerequisites

### Required
- **Docker** (20.10+)
- **Docker Compose** (2.0+)
- **curl** (for downloads)

### Optional
- **Ollama** (for local LLM - setup script can install)
- **Git** (for version control)

---

## 🚀 Quick Setup

### Step 1: Run Setup Script

```bash
cd AutoCoder
./scripts/setup.sh
```

### Step 2: Follow Interactive Prompts

The script will guide you through:

#### 1. Prerequisites Check
- Checks if Docker is installed
- Offers to install Docker if missing
- Verifies Docker Compose

#### 2. LLM Provider Selection
Choose one or more:
- **Ollama** (Local, Free) - Recommended for testing
- **Claude** (Anthropic, Paid) - Best quality
- **Gemini** (Google, Paid) - Good quality

#### 3. Ollama Setup (if selected)
- Checks if Ollama is installed
- Offers to install Ollama
- Downloads AI model (qwen2.5-coder, deepseek-coder, etc.)
- Starts Ollama service

#### 4. API Keys (if using Claude/Gemini)
- Prompts for Anthropic API key
- Prompts for Gemini API key
- Validates keys

#### 5. Workspace Configuration
- Sets workspace directory (default: `~/autocoder-workspace`)
- Creates workspace structure
- Sets permissions

#### 6. Configuration Generation
- Generates `config/.env` file
- Sets all environment variables
- Creates secure secret key

### Step 3: Start AutoCoder

```bash
./scripts/start.sh
```

---

## 🔧 Manual Setup

If you prefer manual setup:

### 1. Install Docker

#### Ubuntu/Debian
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

#### Fedora
```bash
sudo dnf install docker docker-compose
sudo systemctl start docker
sudo usermod -aG docker $USER
```

### 2. Install Ollama (Optional)

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama serve
ollama pull qwen2.5-coder:1.5b
```

### 3. Create Configuration

```bash
cp config/.env.example config/.env
# or use the root template for Docker-first workflows
cp .env.example .env
```

Edit `config/.env`:

```bash
# Workspace
WORKSPACE_ROOT=~/autocoder-workspace

# LLM Providers (add at least one)
ANTHROPIC_API_KEY=sk-ant-xxx
GOOGLE_API_KEY=xxx
OLLAMA_BASE_URL=http://localhost:11434

# Server
API_PORT=8000
FRONTEND_URL=http://localhost:5173

# Security
SECRET_KEY=$(openssl rand -hex 32)
```

### 4. Create Workspace

```bash
mkdir -p ~/autocoder-workspace/{projects,logs,checkpoints,cache}
```

### 5. Start Services

```bash
./scripts/start.sh
```

---

## 🎨 LLM Provider Setup

### Ollama (Local)

**Pros:**
- ✅ Free
- ✅ Private (runs locally)
- ✅ No API limits
- ✅ Fast for small models

**Cons:**
- ⚠️ Requires good hardware
- ⚠️ Quality depends on model size

**Setup:**
```bash
# Install
curl -fsSL https://ollama.com/install.sh | sh

# Download model
ollama pull qwen2.5-coder:1.5b  # Fast, 1GB
# OR
ollama pull qwen2.5-coder:7b    # Better, 4.7GB
# OR
ollama pull deepseek-coder:6.7b # Good, 3.8GB

# Start
ollama serve
```

**Recommended Models:**
- `qwen2.5-coder:1.5b` - Fast, good for testing (1GB)
- `qwen2.5-coder:7b` - Balanced quality/speed (4.7GB)
- `deepseek-coder:6.7b` - High quality (3.8GB)

### Claude (Anthropic)

**Pros:**
- ✅ Best code quality
- ✅ Large context window
- ✅ Good at following instructions

**Cons:**
- ⚠️ Paid ($0.25-$1.25 per million tokens)
- ⚠️ Requires API key

**Setup:**
1. Go to https://console.anthropic.com/
2. Create account
3. Get API key
4. Add to `config/.env`:
   ```bash
   ANTHROPIC_API_KEY=sk-ant-xxx
   ```

**Pricing:**
- Claude 3.5 Sonnet: $3/$15 per million tokens (input/output)
- Claude 3 Haiku: $0.25/$1.25 per million tokens

### Gemini (Google)

**Pros:**
- ✅ Good quality
- ✅ Fast
- ✅ Generous free tier

**Cons:**
- ⚠️ Requires Google account
- ⚠️ Rate limits on free tier

**Setup:**
1. Go to https://makersuite.google.com/app/apikey
2. Create API key
3. Add to `config/.env`:
   ```bash
   GOOGLE_API_KEY=xxx
   ```

**Pricing:**
- Free tier: 60 requests/minute
- Paid: $0.075-$0.30 per million tokens

---

## 📁 Workspace Configuration

### Default Workspace

```
~/autocoder-workspace/
├── projects/      # Generated projects
├── logs/          # Execution logs
├── checkpoints/   # Execution checkpoints
├── cache/         # LLM response cache
└── autocoder.db   # Database
```

### Custom Workspace

During setup, you can specify a custom path:

```bash
# Setup will ask:
Enter workspace path (or press Enter for default): /path/to/my/workspace
```

Or edit `config/.env`:

```bash
WORKSPACE_ROOT=/path/to/my/workspace
```

### Workspace Permissions

Ensure workspace is writable:

```bash
chmod -R 755 ~/autocoder-workspace
chown -R $USER:$USER ~/autocoder-workspace
```

---

## 🔐 Security

### API Keys

- **Never commit** `config/.env` to version control
- Store keys securely
- Use environment-specific keys (dev/prod)
- Rotate keys regularly

### Secret Key

Generated automatically by setup script:

```bash
SECRET_KEY=$(openssl rand -hex 32)
```

Used for:
- Session encryption
- JWT tokens
- Secrets encryption

---

## ✅ Verification

### Check Setup

```bash
# 1. Check Docker
docker --version
docker compose version

# 2. Check Ollama (if using)
curl http://localhost:11434/api/tags

# 3. Check configuration
cat config/.env

# 4. Check workspace
ls -la ~/autocoder-workspace
```

### Test Services

```bash
# Start services
./scripts/start.sh

# Check backend
curl http://localhost:8000/health

# Check frontend
curl http://localhost:5173

# Check API docs
open http://localhost:8000/docs
```

---

## 🐛 Troubleshooting

### Docker Not Found

```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Add user to docker group
sudo usermod -aG docker $USER

# Log out and back in
```

### Ollama Won't Start

```bash
# Check if already running
ps aux | grep ollama

# Kill existing process
pkill ollama

# Start fresh
ollama serve

# Check logs
journalctl -u ollama -f
```

### Permission Denied

```bash
# Fix workspace permissions
sudo chown -R $USER:$USER ~/autocoder-workspace
chmod -R 755 ~/autocoder-workspace

# Fix Docker permissions
sudo usermod -aG docker $USER
# Log out and back in
```

### Port Already in Use

```bash
# Find process using port 8000
lsof -i :8000

# Kill process
kill -9 <PID>

# Or change port in config/.env
API_PORT=8001
```

---

## 🔄 Updating Configuration

### Add New API Key

```bash
# Edit config
nano config/.env

# Add key
ANTHROPIC_API_KEY=sk-ant-xxx

# Restart services
./scripts/stop.sh
./scripts/start.sh
```

### Change Workspace

```bash
# Edit config
nano config/.env

# Change path
WORKSPACE_ROOT=/new/path

# Create new workspace
mkdir -p /new/path/{projects,logs,checkpoints,cache}

# Restart
./scripts/stop.sh
./scripts/start.sh
```

### Switch LLM Provider

```bash
# Edit config
nano config/.env

# Change preference
PREFER_LOCAL_MODELS=false  # Use cloud LLMs
# OR
PREFER_LOCAL_MODELS=true   # Use Ollama

# Restart
./scripts/stop.sh
./scripts/start.sh
```

---

## 📚 Next Steps

After setup:

1. **Start AutoCoder**: `./scripts/start.sh`
2. **Open Web UI**: http://localhost:5173
3. **Create First Project**: Click "Create Project"
4. **Read Guides**: See `docs/guides/`

---

## 🆘 Getting Help

- **Documentation**: `docs/`
- **Troubleshooting**: See above
- **Issues**: [GitHub Issues]
- **Community**: [Discord/Forum]

---

**Setup complete!** Start coding autonomously with `./scripts/start.sh` 🚀
