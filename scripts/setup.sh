#!/bin/bash
# AutoCoder Intelligent Setup Script
# Guides you through complete setup with interactive prompts

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m'

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
CONFIG_DIR="$PROJECT_ROOT/config"
WORKSPACE_DIR="${WORKSPACE_DIR:-$HOME/autocoder-workspace}"

clear
echo -e "${CYAN}"
cat << "EOF"
   ___        __       ______          __         
  / _ | __ __/ /____  / ___/__  ___  / /__ ____  
 / __ |/ // / __/ _ \/ /__/ _ \/ _ \/ / -_) __/  
/_/ |_|\_,_/\__/\___/\___/\___/\___/_/\__/_/     
                                                  
    Intelligent Setup & Configuration
EOF
echo -e "${NC}"
echo ""
echo "This script will guide you through setting up AutoCoder."
echo "It will help you configure:"
echo "  • Docker environment"
echo "  • LLM providers (Ollama, Claude, Gemini)"
echo "  • Workspace directory"
echo "  • API keys"
echo ""
read -p "Press Enter to begin setup..."
clear

# ============================================================================
# STEP 1: Check Prerequisites
# ============================================================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}STEP 1: Checking Prerequisites${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Check Docker
echo -n "Checking Docker... "
if command -v docker &> /dev/null; then
    DOCKER_VERSION=$(docker --version | cut -d' ' -f3 | cut -d',' -f1)
    echo -e "${GREEN}✓ Found (v$DOCKER_VERSION)${NC}"
    DOCKER_INSTALLED=true
else
    echo -e "${RED}✗ Not found${NC}"
    DOCKER_INSTALLED=false
fi

# Check Docker Compose
echo -n "Checking Docker Compose... "
if docker compose version &> /dev/null 2>&1; then
    COMPOSE_VERSION=$(docker compose version --short)
    echo -e "${GREEN}✓ Found (v$COMPOSE_VERSION)${NC}"
    COMPOSE_INSTALLED=true
    COMPOSE_CMD="docker compose"
elif command -v docker-compose &> /dev/null; then
    COMPOSE_VERSION=$(docker-compose --version | cut -d' ' -f3 | cut -d',' -f1)
    echo -e "${GREEN}✓ Found (v$COMPOSE_VERSION)${NC}"
    COMPOSE_INSTALLED=true
    COMPOSE_CMD="docker-compose"
else
    echo -e "${RED}✗ Not found${NC}"
    COMPOSE_INSTALLED=false
fi

# Check Git
echo -n "Checking Git... "
if command -v git &> /dev/null; then
    GIT_VERSION=$(git --version | cut -d' ' -f3)
    echo -e "${GREEN}✓ Found (v$GIT_VERSION)${NC}"
else
    echo -e "${YELLOW}⚠ Not found (optional)${NC}"
fi

# Check curl
echo -n "Checking curl... "
if command -v curl &> /dev/null; then
    echo -e "${GREEN}✓ Found${NC}"
else
    echo -e "${RED}✗ Not found (required)${NC}"
    echo -e "${RED}Please install curl: sudo apt install curl${NC}"
    exit 1
fi

echo ""

# Handle missing Docker
if [ "$DOCKER_INSTALLED" = false ]; then
    echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${YELLOW}Docker is not installed!${NC}"
    echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo "AutoCoder requires Docker to run in an isolated environment."
    echo ""
    echo "Installation instructions:"
    echo "  • Ubuntu/Debian: https://docs.docker.com/engine/install/ubuntu/"
    echo "  • Fedora: https://docs.docker.com/engine/install/fedora/"
    echo "  • Other: https://docs.docker.com/get-docker/"
    echo ""
    read -p "Would you like to install Docker now? (y/n): " install_docker
    
    if [[ $install_docker =~ ^[Yy]$ ]]; then
        echo ""
        echo "Installing Docker..."
        curl -fsSL https://get.docker.com -o get-docker.sh
        sudo sh get-docker.sh
        sudo usermod -aG docker $USER
        rm get-docker.sh
        echo ""
        echo -e "${GREEN}✓ Docker installed!${NC}"
        echo -e "${YELLOW}⚠ You need to log out and back in for group changes to take effect.${NC}"
        echo ""
        read -p "Press Enter to continue..."
    else
        echo ""
        echo -e "${RED}Cannot continue without Docker. Exiting.${NC}"
        exit 1
    fi
fi

if [ "$COMPOSE_INSTALLED" = false ]; then
    echo -e "${RED}Docker Compose is required but not found.${NC}"
    echo "Please install Docker Compose: https://docs.docker.com/compose/install/"
    exit 1
fi

# ============================================================================
# STEP 2: LLM Provider Selection
# ============================================================================
clear
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}STEP 2: LLM Provider Configuration${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "AutoCoder needs at least one LLM provider to generate code."
echo ""
echo "Available options:"
echo "  1. Ollama (Local, Free, Recommended for testing)"
echo "  2. Claude (Anthropic, Paid, Best quality)"
echo "  3. Gemini (Google, Paid, Good quality)"
echo "  4. Configure multiple providers"
echo ""

USE_OLLAMA=false
USE_CLAUDE=false
USE_GEMINI=false

read -p "Which LLM provider(s) would you like to use? (1-4): " llm_choice

case $llm_choice in
    1)
        USE_OLLAMA=true
        echo -e "${GREEN}✓ Will configure Ollama${NC}"
        ;;
    2)
        USE_CLAUDE=true
        echo -e "${GREEN}✓ Will configure Claude${NC}"
        ;;
    3)
        USE_GEMINI=true
        echo -e "${GREEN}✓ Will configure Gemini${NC}"
        ;;
    4)
        echo ""
        read -p "Use Ollama? (y/n): " use_ollama
        [[ $use_ollama =~ ^[Yy]$ ]] && USE_OLLAMA=true
        
        read -p "Use Claude? (y/n): " use_claude
        [[ $use_claude =~ ^[Yy]$ ]] && USE_CLAUDE=true
        
        read -p "Use Gemini? (y/n): " use_gemini
        [[ $use_gemini =~ ^[Yy]$ ]] && USE_GEMINI=true
        ;;
    *)
        echo -e "${RED}Invalid choice. Defaulting to Ollama.${NC}"
        USE_OLLAMA=true
        ;;
esac

# ============================================================================
# STEP 3: Ollama Setup
# ============================================================================
if [ "$USE_OLLAMA" = true ]; then
    clear
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BLUE}STEP 3: Ollama Setup${NC}"
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    
    # Check if Ollama is installed
    echo -n "Checking if Ollama is installed... "
    if command -v ollama &> /dev/null; then
        echo -e "${GREEN}✓ Found${NC}"
        OLLAMA_INSTALLED=true
    else
        echo -e "${YELLOW}✗ Not found${NC}"
        OLLAMA_INSTALLED=false
    fi
    
    # Install Ollama if needed
    if [ "$OLLAMA_INSTALLED" = false ]; then
        echo ""
        echo "Ollama is not installed."
        read -p "Would you like to install Ollama now? (y/n): " install_ollama
        
        if [[ $install_ollama =~ ^[Yy]$ ]]; then
            echo ""
            echo "Installing Ollama..."
            curl -fsSL https://ollama.com/install.sh | sh
            echo -e "${GREEN}✓ Ollama installed!${NC}"
            OLLAMA_INSTALLED=true
        else
            echo -e "${YELLOW}⚠ Skipping Ollama installation${NC}"
            USE_OLLAMA=false
        fi
    fi
    
    # Check if Ollama is running
    if [ "$OLLAMA_INSTALLED" = true ]; then
        echo ""
        echo -n "Checking if Ollama is running... "
        if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
            echo -e "${GREEN}✓ Running${NC}"
            OLLAMA_RUNNING=true
        else
            echo -e "${YELLOW}✗ Not running${NC}"
            OLLAMA_RUNNING=false
            
            echo ""
            echo "Starting Ollama service..."
            if command -v systemctl &> /dev/null; then
                sudo systemctl start ollama 2>/dev/null || true
                sleep 2
                if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
                    echo -e "${GREEN}✓ Ollama started${NC}"
                    OLLAMA_RUNNING=true
                else
                    echo -e "${YELLOW}⚠ Could not start Ollama service${NC}"
                    echo "You may need to run: ollama serve"
                fi
            else
                echo -e "${YELLOW}⚠ Please start Ollama manually: ollama serve${NC}"
            fi
        fi
        
        # Download models
        if [ "$OLLAMA_RUNNING" = true ]; then
            echo ""
            echo "Available coding models:"
            echo "  1. qwen2.5-coder:1.5b (Fast, 1GB)"
            echo "  2. qwen2.5-coder:7b (Balanced, 4.7GB)"
            echo "  3. deepseek-coder:6.7b (Good, 3.8GB)"
            echo "  4. codellama:7b (Good, 3.8GB)"
            echo "  5. Skip model download"
            echo ""
            read -p "Which model would you like to download? (1-5): " model_choice
            
            case $model_choice in
                1)
                    MODEL="qwen2.5-coder:1.5b"
                    ;;
                2)
                    MODEL="qwen2.5-coder:7b"
                    ;;
                3)
                    MODEL="deepseek-coder:6.7b"
                    ;;
                4)
                    MODEL="codellama:7b"
                    ;;
                *)
                    echo -e "${YELLOW}⚠ Skipping model download${NC}"
                    MODEL=""
                    ;;
            esac
            
            if [ -n "$MODEL" ]; then
                echo ""
                echo "Downloading $MODEL (this may take a few minutes)..."
                ollama pull $MODEL
                echo -e "${GREEN}✓ Model downloaded!${NC}"
                OLLAMA_MODEL=$MODEL
            fi
        fi
    fi
fi

# ============================================================================
# STEP 4: API Keys Configuration
# ============================================================================
clear
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}STEP 4: API Keys Configuration${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

ANTHROPIC_KEY=""
GEMINI_KEY=""

if [ "$USE_CLAUDE" = true ]; then
    echo "Claude (Anthropic) API Key:"
    echo "  Get your key from: https://console.anthropic.com/"
    echo ""
    read -p "Enter your Anthropic API key (or press Enter to skip): " ANTHROPIC_KEY
    if [ -n "$ANTHROPIC_KEY" ]; then
        echo -e "${GREEN}✓ Claude API key saved${NC}"
    else
        echo -e "${YELLOW}⚠ Skipping Claude configuration${NC}"
        USE_CLAUDE=false
    fi
    echo ""
fi

if [ "$USE_GEMINI" = true ]; then
    echo "Gemini (Google) API Key:"
    echo "  Get your key from: https://makersuite.google.com/app/apikey"
    echo ""
    read -p "Enter your Gemini API key (or press Enter to skip): " GEMINI_KEY
    if [ -n "$GEMINI_KEY" ]; then
        echo -e "${GREEN}✓ Gemini API key saved${NC}"
    else
        echo -e "${YELLOW}⚠ Skipping Gemini configuration${NC}"
        USE_GEMINI=false
    fi
    echo ""
fi

# ============================================================================
# STEP 5: Workspace Configuration
# ============================================================================
clear
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}STEP 5: Workspace Configuration${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "AutoCoder needs a workspace directory to store:"
echo "  • Generated projects"
echo "  • Execution logs"
echo "  • Checkpoints"
echo "  • Database"
echo ""
echo "This directory is separate from the AutoCoder application."
echo "You can safely delete it to reset everything."
echo ""
echo "Default: $HOME/autocoder-workspace"
echo ""
read -p "Enter workspace path (or press Enter for default): " custom_workspace

if [ -n "$custom_workspace" ]; then
    WORKSPACE_DIR="$custom_workspace"
fi

echo ""
echo "Workspace will be: $WORKSPACE_DIR"
echo ""

# Create workspace
if [ ! -d "$WORKSPACE_DIR" ]; then
    echo "Creating workspace directory..."
    mkdir -p "$WORKSPACE_DIR"/{projects,logs,checkpoints,cache}
    echo -e "${GREEN}✓ Workspace created${NC}"
else
    echo -e "${GREEN}✓ Workspace already exists${NC}"
fi

# ============================================================================
# STEP 6: Generate Configuration
# ============================================================================
clear
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}STEP 6: Generating Configuration${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Generate .env file
ENV_FILE="$CONFIG_DIR/.env"

echo "Creating configuration file: $ENV_FILE"
echo ""

cat > "$ENV_FILE" << EOF
# AutoCoder Configuration
# Generated by setup.sh on $(date)

# ============================================================================
# WORKSPACE CONFIGURATION
# ============================================================================
WORKSPACE_ROOT=$WORKSPACE_DIR
PROJECTS_DIR=$WORKSPACE_DIR/projects
LOG_DIR=$WORKSPACE_DIR/logs
CHECKPOINT_DIR=$WORKSPACE_DIR/checkpoints
CACHE_DIR=$WORKSPACE_DIR/cache

# Database
DATABASE_URL=sqlite:///$WORKSPACE_DIR/autocoder.db

# ============================================================================
# LLM PROVIDERS
# ============================================================================
EOF

if [ "$USE_CLAUDE" = true ] && [ -n "$ANTHROPIC_KEY" ]; then
    echo "ANTHROPIC_API_KEY=$ANTHROPIC_KEY" >> "$ENV_FILE"
else
    echo "# ANTHROPIC_API_KEY=your_key_here" >> "$ENV_FILE"
fi

if [ "$USE_GEMINI" = true ] && [ -n "$GEMINI_KEY" ]; then
    echo "GOOGLE_API_KEY=$GEMINI_KEY" >> "$ENV_FILE"
else
    echo "# GOOGLE_API_KEY=your_key_here" >> "$ENV_FILE"
fi

cat >> "$ENV_FILE" << EOF

# Ollama Configuration
EOF

if [ "$USE_OLLAMA" = true ]; then
    echo "OLLAMA_BASE_URL=http://localhost:11434" >> "$ENV_FILE"
    if [ -n "$OLLAMA_MODEL" ]; then
        echo "OLLAMA_DEFAULT_MODEL=$OLLAMA_MODEL" >> "$ENV_FILE"
    else
        echo "OLLAMA_DEFAULT_MODEL=qwen2.5-coder:1.5b" >> "$ENV_FILE"
    fi
else
    echo "# OLLAMA_BASE_URL=http://localhost:11434" >> "$ENV_FILE"
    echo "# OLLAMA_DEFAULT_MODEL=qwen2.5-coder:1.5b" >> "$ENV_FILE"
fi

cat >> "$ENV_FILE" << EOF

# ============================================================================
# SERVER CONFIGURATION
# ============================================================================
API_HOST=0.0.0.0
API_PORT=8000
API_RELOAD=true
FRONTEND_URL=http://localhost:5173

# Security
SECRET_KEY=$(openssl rand -hex 32 2>/dev/null || echo "change-this-secret-key-in-production")

# ============================================================================
# GIT CONFIGURATION
# ============================================================================
GIT_AUTO_COMMIT=true
GIT_AUTO_PUSH=false
GIT_PUSH_INTERVAL=3600

# ============================================================================
# LOGGING
# ============================================================================
LOG_LEVEL=INFO
LOG_FORMAT=json

# ============================================================================
# EXECUTION ENGINE
# ============================================================================
MAX_RETRIES=3
CHECKPOINT_INTERVAL=300
EXECUTION_TIMEOUT=3600

# ============================================================================
# LLM ROUTER
# ============================================================================
PREFER_LOCAL_MODELS=true
MAX_COST_PER_PROJECT=10.00
EOF

echo -e "${GREEN}✓ Configuration file created${NC}"

# ============================================================================
# STEP 7: Summary
# ============================================================================
clear
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✓ Setup Complete!${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "Configuration Summary:"
echo ""
echo "  Workspace: $WORKSPACE_DIR"
echo "  Config: $ENV_FILE"
echo ""
echo "  LLM Providers:"
[ "$USE_OLLAMA" = true ] && echo "    ✓ Ollama (Local)" || echo "    ✗ Ollama"
[ "$USE_CLAUDE" = true ] && echo "    ✓ Claude (Anthropic)" || echo "    ✗ Claude"
[ "$USE_GEMINI" = true ] && echo "    ✓ Gemini (Google)" || echo "    ✗ Gemini"
echo ""
echo "Next steps:"
echo ""
echo "  1. Start AutoCoder:"
echo -e "     ${CYAN}cd $PROJECT_ROOT && ./scripts/start.sh${NC}"
echo ""
echo "  2. Open web interface:"
echo -e "     ${CYAN}http://localhost:5173${NC}"
echo ""
echo "  3. Create your first project and watch it code!"
echo ""
echo "For help, see: $PROJECT_ROOT/docs/guides/"
echo ""
read -p "Press Enter to exit setup..."
