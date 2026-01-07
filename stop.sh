#!/bin/bash
# AutoCoder Stop Script

echo "🛑 Stopping AutoCoder..."

if docker compose version &> /dev/null; then
    docker compose down
else
    docker-compose down
fi

echo "✅ AutoCoder stopped"
echo ""
echo "To start again: ./start.sh"
echo "To clean workspace: rm -rf ~/autocoder-workspace/*"
