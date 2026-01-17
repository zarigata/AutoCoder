#!/bin/bash

# AutoCoder Docker Startup Script
# This script ensures all services start correctly in Docker

set -e

echo "=========================================="
echo "AutoCoder V2.0 - Docker Startup"
echo "=========================================="
echo ""

# Create necessary directories
echo "Creating workspace directories..."
mkdir -p workspace/projects
mkdir -p data
mkdir -p logs

# Start services
echo ""
echo "Starting Docker services..."
docker compose up -d postgres redis ollama

echo ""
echo "Waiting for services to be healthy..."
sleep 10

# Pull Ollama model
echo ""
echo "Pulling Ollama model (this may take a while on first run)..."
docker compose exec -T ollama ollama pull qwen2.5-coder:7b || echo "Note: Ollama model will be pulled on first use"

# Start frontend (demo backend)
echo ""
echo "Starting frontend service..."
docker compose up -d frontend

echo ""
echo "=========================================="
echo "AutoCoder is starting up!"
echo "=========================================="
echo ""
echo "Services:"
echo "  - Frontend (Demo Backend): http://localhost:8000"
echo "  - Ollama API: http://localhost:11434"
echo "  - PostgreSQL: localhost:5432"
echo "  - Redis: localhost:6379"
echo ""
echo "To view logs:"
echo "  docker compose logs -f frontend"
echo ""
echo "To stop all services:"
echo "  docker compose down"
echo ""
echo "Open your browser to: http://localhost:8000/enhanced_app.html"
echo "=========================================="
