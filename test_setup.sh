#!/bin/bash
# Test script to verify Docker and CLI setup

echo "=== AutoCoder Setup Verification ==="
echo ""

# Test 1: Check Docker compose configuration
echo "Test 1: Docker Compose Configuration"
if docker compose config --services > /dev/null 2>&1; then
    echo "✅ Docker compose configuration is valid"
    docker compose config --services | sed 's/^/   - /'
else
    echo "❌ Docker compose configuration has errors"
    exit 1
fi
echo ""

# Test 2: Check if pyproject.toml has correct CLI entry point
echo "Test 2: CLI Entry Point"
if grep -q 'autocoder = "cli.main:main"' backend/pyproject.toml; then
    echo "✅ CLI entry point is correct: cli.main:main"
else
    echo "❌ CLI entry point is incorrect"
    exit 1
fi
echo ""

# Test 3: Check if .env.example exists and is not empty
echo "Test 3: Environment Configuration"
if [ -f .env.example ] && [ -s .env.example ]; then
    echo "✅ .env.example exists and is not empty"
    echo "   Size: $(wc -l < .env.example) lines"
else
    echo "❌ .env.example is missing or empty"
    exit 1
fi
echo ""

# Test 4: Check if config/.env exists
echo "Test 4: Config Directory"
if [ -f config/.env ]; then
    echo "✅ config/.env exists"
else
    echo "⚠️  config/.env does not exist (may need to create from .env.example)"
fi
echo ""

# Test 5: Check if Dockerfiles exist
echo "Test 5: Dockerfile Existence"
if [ -f Dockerfile ] && [ -s Dockerfile ]; then
    echo "✅ Dockerfile exists and is not empty"
else
    echo "❌ Dockerfile is missing or empty"
    exit 1
fi

if [ -f Dockerfile.frontend ] && [ -s Dockerfile.frontend ]; then
    echo "✅ Dockerfile.frontend exists and is not empty"
else
    echo "❌ Dockerfile.frontend is missing or empty"
    exit 1
fi
echo ""

# Test 6: Check if CLI main.py has main() function
echo "Test 6: CLI Main Function"
if grep -q "def main():" cli/main.py; then
    echo "✅ CLI main() function exists"
else
    echo "❌ CLI main() function is missing"
    exit 1
fi
echo ""

echo "=== All Tests Passed! ✅ ==="
echo ""
echo "Next steps:"
echo "  1. Create .env from .env.example if needed"
echo "  2. Run: docker compose up -d"
echo "  3. Install CLI: cd backend && pip install -e ."
echo "  4. Test CLI: autocoder --help"
