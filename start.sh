#!/bin/bash
# AutoCoder One-Click Startup Script
# Starts the entire system with Docker Compose

set -e

echo "🤖 AutoCoder - One-Click Startup"
echo "=================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker is not installed${NC}"
    echo "Please install Docker: https://docs.docker.com/get-docker/"
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo -e "${RED}❌ Docker Compose is not installed${NC}"
    echo "Please install Docker Compose: https://docs.docker.com/compose/install/"
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo -e "${YELLOW}⚠️  .env file not found, creating from .env.example${NC}"
    cp .env.example .env
    echo -e "${GREEN}✅ Created .env file${NC}"
    echo ""
    echo -e "${YELLOW}Please edit .env file and add your API keys:${NC}"
    echo "  - ANTHROPIC_API_KEY (for Claude)"
    echo "  - GEMINI_API_KEY (for Gemini)"
    echo "  - Or use Ollama (no API key needed)"
    echo ""
    read -p "Press Enter to continue or Ctrl+C to edit .env first..."
fi

# Create workspace directory if it doesn't exist
WORKSPACE_PATH="${WORKSPACE_PATH:-$HOME/autocoder-workspace}"
if [ ! -d "$WORKSPACE_PATH" ]; then
    echo -e "${BLUE}📁 Creating workspace directory: $WORKSPACE_PATH${NC}"
    mkdir -p "$WORKSPACE_PATH"/{projects,logs,checkpoints,cache}
    echo -e "${GREEN}✅ Workspace created${NC}"
fi

echo ""
echo -e "${BLUE}🚀 Starting AutoCoder...${NC}"
echo ""

# Stop any existing containers
echo "Stopping existing containers..."
docker-compose down 2>/dev/null || true

# Build and start containers
echo ""
echo "Building and starting containers..."
echo ""

if docker compose version &> /dev/null; then
    # Docker Compose V2
    docker compose up -d --build
else
    # Docker Compose V1
    docker-compose up -d --build
fi

echo ""
echo -e "${GREEN}✅ AutoCoder is starting!${NC}"
echo ""
echo "Services:"
echo "  🌐 Frontend:  http://localhost:5173"
echo "  🔧 Backend:   http://localhost:8000"
echo "  🔧 API Docs:  http://localhost:8000/docs"
echo "  🤖 Ollama:    http://localhost:11434 (if enabled)"
echo ""
echo "Workspace: $WORKSPACE_PATH"
echo ""
echo "Waiting for services to be ready..."

# Wait for backend to be healthy
MAX_WAIT=60
WAITED=0
while [ $WAITED -lt $MAX_WAIT ]; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Backend is ready!${NC}"
        break
    fi
    echo -n "."
    sleep 2
    WAITED=$((WAITED + 2))
done

if [ $WAITED -ge $MAX_WAIT ]; then
    echo -e "${RED}❌ Backend failed to start within ${MAX_WAIT}s${NC}"
    echo "Check logs with: docker-compose logs backend"
    exit 1
fi

# Wait for frontend to be healthy
WAITED=0
while [ $WAITED -lt $MAX_WAIT ]; do
    if curl -s http://localhost:5173 > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Frontend is ready!${NC}"
        break
    fi
    echo -n "."
    sleep 2
    WAITED=$((WAITED + 2))
done

if [ $WAITED -ge $MAX_WAIT ]; then
    echo -e "${RED}❌ Frontend failed to start within ${MAX_WAIT}s${NC}"
    echo "Check logs with: docker-compose logs frontend"
    exit 1
fi

echo ""
echo -e "${GREEN}🎉 AutoCoder is ready!${NC}"
echo ""
echo "Open your browser to: ${BLUE}http://localhost:5173${NC}"
echo ""
echo "Useful commands:"
echo "  📊 View logs:        docker-compose logs -f"
echo "  🔄 Restart:          docker-compose restart"
echo "  ⏹️  Stop:             docker-compose down"
echo "  🗑️  Clean workspace:  rm -rf $WORKSPACE_PATH/*"
echo ""
echo "Press Ctrl+C to view logs, or close this terminal to run in background"
echo ""

# Follow logs
docker-compose logs -f
