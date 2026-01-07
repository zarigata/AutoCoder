#!/bin/bash
# AutoCoder Start Script
# Starts all services with Docker Compose

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# Get directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DOCKER_DIR="$PROJECT_ROOT/docker"
CONFIG_DIR="$PROJECT_ROOT/config"

clear
echo -e "${CYAN}🤖 AutoCoder - Starting Services${NC}"
echo "=================================="
echo ""

# Check if setup has been run
if [ ! -f "$CONFIG_DIR/.env" ]; then
    echo -e "${YELLOW}⚠️  Configuration not found!${NC}"
    echo ""
    echo "It looks like you haven't run the setup yet."
    echo ""
    read -p "Would you like to run the setup now? (y/n): " run_setup
    
    if [[ $run_setup =~ ^[Yy]$ ]]; then
        "$SCRIPT_DIR/setup.sh"
        echo ""
        echo "Setup complete! Starting services..."
        sleep 2
    else
        echo ""
        echo -e "${RED}Cannot start without configuration.${NC}"
        echo "Please run: ./scripts/setup.sh"
        exit 1
    fi
fi

# Check Docker
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker is not installed${NC}"
    echo "Please run: ./scripts/setup.sh"
    exit 1
fi

# Determine Docker Compose command
if docker compose version &> /dev/null 2>&1; then
    COMPOSE_CMD="docker compose"
elif command -v docker-compose &> /dev/null; then
    COMPOSE_CMD="docker-compose"
else
    echo -e "${RED}❌ Docker Compose is not installed${NC}"
    echo "Please run: ./scripts/setup.sh"
    exit 1
fi

# Get workspace path from config
WORKSPACE_PATH=$(grep "^WORKSPACE_ROOT=" "$CONFIG_DIR/.env" | cut -d'=' -f2)
WORKSPACE_PATH=${WORKSPACE_PATH:-$HOME/autocoder-workspace}

# Ensure workspace exists
if [ ! -d "$WORKSPACE_PATH" ]; then
    echo "Creating workspace: $WORKSPACE_PATH"
    mkdir -p "$WORKSPACE_PATH"/{projects,logs,checkpoints,cache}
fi

echo "Configuration:"
echo "  • Config: $CONFIG_DIR/.env"
echo "  • Workspace: $WORKSPACE_PATH"
echo "  • Docker: $DOCKER_DIR"
echo ""

# Stop any existing containers
echo "Stopping existing containers..."
cd "$DOCKER_DIR"
$COMPOSE_CMD down 2>/dev/null || true

# Start services
echo ""
echo "Building and starting services..."
echo ""

# Export workspace path for docker-compose
export WORKSPACE_PATH

$COMPOSE_CMD up -d --build

echo ""
echo -e "${GREEN}✓ Services starting...${NC}"
echo ""

# Wait for backend
echo "Waiting for backend to be ready..."
MAX_WAIT=60
WAITED=0

while [ $WAITED -lt $MAX_WAIT ]; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo -e "${GREEN}✓ Backend is ready!${NC}"
        break
    fi
    echo -n "."
    sleep 2
    WAITED=$((WAITED + 2))
done

if [ $WAITED -ge $MAX_WAIT ]; then
    echo ""
    echo -e "${RED}❌ Backend failed to start${NC}"
    echo ""
    echo "Check logs with:"
    echo "  cd $DOCKER_DIR && $COMPOSE_CMD logs backend"
    exit 1
fi

# Wait for frontend
echo "Waiting for frontend to be ready..."
WAITED=0

while [ $WAITED -lt $MAX_WAIT ]; do
    if curl -s http://localhost:5173 > /dev/null 2>&1; then
        echo -e "${GREEN}✓ Frontend is ready!${NC}"
        break
    fi
    echo -n "."
    sleep 2
    WAITED=$((WAITED + 2))
done

if [ $WAITED -ge $MAX_WAIT ]; then
    echo ""
    echo -e "${RED}❌ Frontend failed to start${NC}"
    echo ""
    echo "Check logs with:"
    echo "  cd $DOCKER_DIR && $COMPOSE_CMD logs frontend"
    exit 1
fi

# Success!
clear
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✓ AutoCoder is Running!${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "Access AutoCoder:"
echo ""
echo -e "  🌐 Web Interface:  ${CYAN}http://localhost:5173${NC}"
echo -e "  🔧 API:            ${CYAN}http://localhost:8000${NC}"
echo -e "  📚 API Docs:       ${CYAN}http://localhost:8000/docs${NC}"
echo ""
echo "Workspace: $WORKSPACE_PATH"
echo ""
echo "Useful commands:"
echo ""
echo "  📊 View logs:       cd $DOCKER_DIR && $COMPOSE_CMD logs -f"
echo "  🔄 Restart:         cd $DOCKER_DIR && $COMPOSE_CMD restart"
echo "  ⏹️  Stop:            $SCRIPT_DIR/stop.sh"
echo "  🗑️  Clean workspace: rm -rf $WORKSPACE_PATH/*"
echo ""
echo -e "${YELLOW}Press Ctrl+C to view logs, or close this terminal to run in background${NC}"
echo ""

# Follow logs
cd "$DOCKER_DIR"
$COMPOSE_CMD logs -f
