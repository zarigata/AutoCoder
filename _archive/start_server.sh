#!/bin/bash
set -e

echo "Starting AutoCoder Server..."
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 not found"
    exit 1
fi

# Check dependencies
echo "Checking dependencies..."
python3 -c "import fastapi, uvicorn, httpx, pydantic" 2>/dev/null || {
    echo "Installing dependencies..."
    pip install --user fastapi uvicorn httpx pydantic
}

# Create workspace
mkdir -p workspace/projects

# Start server
echo ""
echo "Starting server on http://localhost:8000"
echo "Press Ctrl+C to stop"
echo ""

cd frontend
exec python3 -m uvicorn demo_backend:app --host 0.0.0.0 --port 8000 --reload
