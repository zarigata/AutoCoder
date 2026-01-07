#!/bin/bash
# AutoCoder Stop Script

# Get directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DOCKER_DIR="$PROJECT_ROOT/docker"

echo "🛑 Stopping AutoCoder..."

cd "$DOCKER_DIR"

if docker compose version &> /dev/null; then
    docker compose down
else
    docker-compose down
fi

echo "✅ AutoCoder stopped"
echo ""
echo "To start again: $SCRIPT_DIR/start.sh"
echo "To clean workspace: rm -rf ~/autocoder-workspace/*"
