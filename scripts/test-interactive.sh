#!/bin/bash
# AutoCoder Test Execution Script
# Runs comprehensive tests and starts servers for manual testing

set -e

echo "🤖 AutoCoder Test Execution Script"
echo "=================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if we're in the right directory
if [ ! -d "backend" ] || [ ! -d "frontend" ]; then
    echo -e "${RED}❌ Error: Must run from AutoCoder root directory${NC}"
    exit 1
fi

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo "📋 Checking Prerequisites..."
echo ""

# Check Python
if command_exists python3; then
    PYTHON_VERSION=$(python3 --version)
    echo -e "${GREEN}✅ Python: $PYTHON_VERSION${NC}"
else
    echo -e "${RED}❌ Python 3 not found${NC}"
    exit 1
fi

# Check Node
if command_exists node; then
    NODE_VERSION=$(node --version)
    echo -e "${GREEN}✅ Node: $NODE_VERSION${NC}"
else
    echo -e "${YELLOW}⚠️  Node.js not found (needed for frontend)${NC}"
fi

# Check Ollama
if command_exists ollama; then
    echo -e "${GREEN}✅ Ollama installed${NC}"
    
    # Check if Ollama is running
    if curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
        echo -e "${GREEN}✅ Ollama is running${NC}"
    else
        echo -e "${YELLOW}⚠️  Ollama not running. Start with: ollama serve${NC}"
    fi
else
    echo -e "${YELLOW}⚠️  Ollama not found${NC}"
fi

echo ""
echo "=================================="
echo ""

# Ask what to do
echo "What would you like to do?"
echo "1) Run quick verification tests"
echo "2) Run comprehensive unit tests"
echo "3) Run end-to-end test"
echo "4) Start backend server"
echo "5) Start frontend server"
echo "6) Start both servers"
echo "7) Run all tests then start servers"
echo "8) Exit"
echo ""
read -p "Enter choice [1-8]: " choice

case $choice in
    1)
        echo ""
        echo "🔍 Running Quick Verification..."
        python3 test_quick_verify.py
        ;;
    2)
        echo ""
        echo "🧪 Running Unit Tests..."
        cd backend
        python3 -m pytest tests/ -v
        ;;
    3)
        echo ""
        echo "🔄 Running End-to-End Test..."
        python3 run_tests.py --e2e --show-output
        ;;
    4)
        echo ""
        echo "🚀 Starting Backend Server..."
        echo "   URL: http://localhost:8000"
        echo "   Press Ctrl+C to stop"
        echo ""
        cd backend
        python3 -m app.main
        ;;
    5)
        echo ""
        echo "🚀 Starting Frontend Server..."
        echo "   URL: http://localhost:5173"
        echo "   Press Ctrl+C to stop"
        echo ""
        cd frontend
        npm run dev
        ;;
    6)
        echo ""
        echo "🚀 Starting Both Servers..."
        echo "   Backend: http://localhost:8000"
        echo "   Frontend: http://localhost:5173"
        echo "   Press Ctrl+C to stop both"
        echo ""
        
        # Start backend in background
        cd backend
        python3 -m app.main &
        BACKEND_PID=$!
        cd ..
        
        # Wait a bit for backend to start
        sleep 3
        
        # Start frontend in background
        cd frontend
        npm run dev &
        FRONTEND_PID=$!
        cd ..
        
        echo ""
        echo "Servers started!"
        echo "Backend PID: $BACKEND_PID"
        echo "Frontend PID: $FRONTEND_PID"
        echo ""
        echo "Press Ctrl+C to stop both servers"
        
        # Wait for Ctrl+C
        trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT
        wait
        ;;
    7)
        echo ""
        echo "🧪 Running All Tests First..."
        python3 test_quick_verify.py
        
        if [ $? -eq 0 ]; then
            echo ""
            echo "✅ Tests passed! Starting servers..."
            echo ""
            
            # Start backend
            cd backend
            python3 -m app.main &
            BACKEND_PID=$!
            cd ..
            
            sleep 3
            
            # Start frontend
            cd frontend
            npm run dev &
            FRONTEND_PID=$!
            cd ..
            
            echo ""
            echo "🎉 Servers running!"
            echo "   Backend: http://localhost:8000"
            echo "   Frontend: http://localhost:5173"
            echo ""
            echo "Press Ctrl+C to stop"
            
            trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT
            wait
        else
            echo ""
            echo -e "${RED}❌ Tests failed. Fix issues before starting servers.${NC}"
            exit 1
        fi
        ;;
    8)
        echo "Goodbye!"
        exit 0
        ;;
    *)
        echo -e "${RED}Invalid choice${NC}"
        exit 1
        ;;
esac
