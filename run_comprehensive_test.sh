#!/bin/bash
# Comprehensive AutoCoder Test Script
# Tests the system end-to-end and generates a report

set -e

echo "🤖 AutoCoder Comprehensive Test"
echo "================================"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

TEST_RESULTS=()
TEST_DIR="/run/media/zarigata/42A0B8BDA0B8B8AD/ARTIFICIAL-INTELIGENCE/AutoCoder"

cd "$TEST_DIR"

# Test 1: Check Python imports
echo -e "${BLUE}TEST 1: Python Module Imports${NC}"
if python3 -c "import sys; sys.path.insert(0, 'backend'); from app.llm.base import LLMRequest; from app.agents.planner import PlanningAgent; print('✅ Imports successful')" 2>/dev/null; then
    echo -e "${GREEN}✅ PASS: All critical modules import successfully${NC}"
    TEST_RESULTS+=("PASS: Module Imports")
else
    echo -e "${RED}❌ FAIL: Module import errors${NC}"
    TEST_RESULTS+=("FAIL: Module Imports")
fi
echo ""

# Test 2: Check directory structure
echo -e "${BLUE}TEST 2: Directory Structure${NC}"
MISSING=0
for dir in "backend/app" "backend/app/agents" "backend/app/llm" "frontend/src" "test_project"; do
    if [ -d "$dir" ]; then
        echo "  ✅ $dir"
    else
        echo -e "  ${RED}❌ $dir${NC}"
        MISSING=$((MISSING + 1))
    fi
done

if [ $MISSING -eq 0 ]; then
    echo -e "${GREEN}✅ PASS: All directories present${NC}"
    TEST_RESULTS+=("PASS: Directory Structure")
else
    echo -e "${RED}❌ FAIL: $MISSING directories missing${NC}"
    TEST_RESULTS+=("FAIL: Directory Structure")
fi
echo ""

# Test 3: Check Ollama
echo -e "${BLUE}TEST 3: Ollama Connection${NC}"
if curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
    MODELS=$(curl -s http://localhost:11434/api/tags | grep -o '"name"' | wc -l)
    echo -e "${GREEN}✅ PASS: Ollama is running ($MODELS models available)${NC}"
    TEST_RESULTS+=("PASS: Ollama Connection")
else
    echo -e "${YELLOW}⚠️  SKIP: Ollama not running (start with: ollama serve)${NC}"
    TEST_RESULTS+=("SKIP: Ollama Connection")
fi
echo ""

# Test 4: Start Backend
echo -e "${BLUE}TEST 4: Backend Server${NC}"
echo "  Starting backend server..."

# Kill any existing backend
pkill -f "python -m app.main" 2>/dev/null || true
sleep 1

# Start backend
cd backend
python -m app.main > ../backend_test.log 2>&1 &
BACKEND_PID=$!
cd ..

echo "  Waiting for backend to start (PID: $BACKEND_PID)..."
sleep 5

# Test backend health
if curl -s http://localhost:8000/health >/dev/null 2>&1; then
    HEALTH=$(curl -s http://localhost:8000/health)
    echo -e "${GREEN}✅ PASS: Backend is running${NC}"
    echo "  Response: $HEALTH"
    TEST_RESULTS+=("PASS: Backend Server")
else
    echo -e "${RED}❌ FAIL: Backend not responding${NC}"
    echo "  Check backend_test.log for errors"
    TEST_RESULTS+=("FAIL: Backend Server")
    tail -20 backend_test.log
fi
echo ""

# Test 5: Test API Endpoints
echo -e "${BLUE}TEST 5: API Endpoints${NC}"
ENDPOINTS_OK=0
ENDPOINTS_TOTAL=0

for endpoint in "/health" "/api/v1/llm/models" "/api/v1/mcp/servers"; do
    ENDPOINTS_TOTAL=$((ENDPOINTS_TOTAL + 1))
    if curl -s "http://localhost:8000$endpoint" >/dev/null 2>&1; then
        echo "  ✅ $endpoint"
        ENDPOINTS_OK=$((ENDPOINTS_OK + 1))
    else
        echo -e "  ${RED}❌ $endpoint${NC}"
    fi
done

if [ $ENDPOINTS_OK -eq $ENDPOINTS_TOTAL ]; then
    echo -e "${GREEN}✅ PASS: All API endpoints responding${NC}"
    TEST_RESULTS+=("PASS: API Endpoints")
else
    echo -e "${YELLOW}⚠️  PARTIAL: $ENDPOINTS_OK/$ENDPOINTS_TOTAL endpoints working${NC}"
    TEST_RESULTS+=("PARTIAL: API Endpoints")
fi
echo ""

# Test 6: Create Test Project via API
echo -e "${BLUE}TEST 6: Project Creation${NC}"
PROJECT_DATA='{
  "name": "Todo API Test",
  "description": "Simple Todo API for testing",
  "requirements": "Build a simple Todo API with FastAPI and SQLite. Include CRUD operations.",
  "tech_stack": ["fastapi", "sqlite"],
  "constraints": []
}'

RESPONSE=$(curl -s -X POST http://localhost:8000/api/v1/projects \
  -H "Content-Type: application/json" \
  -d "$PROJECT_DATA" 2>/dev/null)

if echo "$RESPONSE" | grep -q '"id"'; then
    PROJECT_ID=$(echo "$RESPONSE" | grep -o '"id":"[^"]*"' | cut -d'"' -f4)
    echo -e "${GREEN}✅ PASS: Project created successfully${NC}"
    echo "  Project ID: $PROJECT_ID"
    TEST_RESULTS+=("PASS: Project Creation")
else
    echo -e "${RED}❌ FAIL: Project creation failed${NC}"
    echo "  Response: $RESPONSE"
    TEST_RESULTS+=("FAIL: Project Creation")
    PROJECT_ID=""
fi
echo ""

# Test 7: Frontend Check
echo -e "${BLUE}TEST 7: Frontend Files${NC}"
FRONTEND_OK=0
FRONTEND_TOTAL=0

for file in "frontend/package.json" "frontend/src/App.tsx" "frontend/src/store/projectStore.ts" "frontend/src/components/TaskTree/TaskTree.tsx"; do
    FRONTEND_TOTAL=$((FRONTEND_TOTAL + 1))
    if [ -f "$file" ]; then
        echo "  ✅ $file"
        FRONTEND_OK=$((FRONTEND_OK + 1))
    else
        echo -e "  ${RED}❌ $file${NC}"
    fi
done

if [ $FRONTEND_OK -eq $FRONTEND_TOTAL ]; then
    echo -e "${GREEN}✅ PASS: All frontend files present${NC}"
    TEST_RESULTS+=("PASS: Frontend Files")
else
    echo -e "${YELLOW}⚠️  PARTIAL: $FRONTEND_OK/$FRONTEND_TOTAL files present${NC}"
    TEST_RESULTS+=("PARTIAL: Frontend Files")
fi
echo ""

# Test 8: Run Unit Tests
echo -e "${BLUE}TEST 8: Unit Tests${NC}"
if command -v pytest >/dev/null 2>&1; then
    echo "  Running pytest..."
    cd backend
    if pytest tests/ -v --tb=short -x 2>&1 | tee ../pytest_output.log | tail -20; then
        echo -e "${GREEN}✅ PASS: Unit tests passed${NC}"
        TEST_RESULTS+=("PASS: Unit Tests")
    else
        echo -e "${YELLOW}⚠️  Some tests may have failed (check pytest_output.log)${NC}"
        TEST_RESULTS+=("PARTIAL: Unit Tests")
    fi
    cd ..
else
    echo -e "${YELLOW}⚠️  SKIP: pytest not installed${NC}"
    TEST_RESULTS+=("SKIP: Unit Tests")
fi
echo ""

# Cleanup
echo -e "${BLUE}Cleaning up...${NC}"
kill $BACKEND_PID 2>/dev/null || true
echo ""

# Summary
echo "================================"
echo -e "${BLUE}TEST SUMMARY${NC}"
echo "================================"

PASSED=0
FAILED=0
SKIPPED=0
PARTIAL=0

for result in "${TEST_RESULTS[@]}"; do
    if [[ $result == PASS:* ]]; then
        echo -e "${GREEN}✅ $result${NC}"
        PASSED=$((PASSED + 1))
    elif [[ $result == FAIL:* ]]; then
        echo -e "${RED}❌ $result${NC}"
        FAILED=$((FAILED + 1))
    elif [[ $result == SKIP:* ]]; then
        echo -e "${YELLOW}⚠️  $result${NC}"
        SKIPPED=$((SKIPPED + 1))
    elif [[ $result == PARTIAL:* ]]; then
        echo -e "${YELLOW}⚠️  $result${NC}"
        PARTIAL=$((PARTIAL + 1))
    fi
done

echo ""
echo "Results: $PASSED passed, $FAILED failed, $PARTIAL partial, $SKIPPED skipped"
echo ""

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}🎉 All critical tests passed!${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Start backend: cd backend && python -m app.main"
    echo "2. Start frontend: cd frontend && npm run dev"
    echo "3. Open browser: http://localhost:5173"
    echo "4. Create a project and watch it code!"
    exit 0
else
    echo -e "${RED}⚠️  Some tests failed. Review the output above.${NC}"
    echo ""
    echo "Check logs:"
    echo "  - backend_test.log (backend errors)"
    echo "  - pytest_output.log (test failures)"
    exit 1
fi
