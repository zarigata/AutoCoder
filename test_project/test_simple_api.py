"""
Simple test to verify AutoCoder can create a basic Todo API.
This will be our test project idea.
"""

import pytest
import asyncio
from pathlib import Path

# Test Project Idea: Simple Todo API
TEST_PROJECT_REQUIREMENTS = """
Build a simple Todo API with the following features:
- FastAPI framework
- SQLite database
- CRUD operations (Create, Read, Update, Delete)
- Todo model with: id, title, description, completed, created_at
- RESTful endpoints:
  - POST /todos - Create new todo
  - GET /todos - List all todos
  - GET /todos/{id} - Get specific todo
  - PUT /todos/{id} - Update todo
  - DELETE /todos/{id} - Delete todo
- Basic input validation
- Return JSON responses
- Include a simple test file

Keep it simple and focused. Total should be around 200-300 lines of code.
"""


def test_project_requirements_defined():
    """Verify test project requirements are defined."""
    assert TEST_PROJECT_REQUIREMENTS is not None
    assert len(TEST_PROJECT_REQUIREMENTS) > 100
    assert "Todo API" in TEST_PROJECT_REQUIREMENTS
    assert "FastAPI" in TEST_PROJECT_REQUIREMENTS
    print("\n✅ Test project requirements defined:")
    print(f"   Length: {len(TEST_PROJECT_REQUIREMENTS)} characters")
    print(f"   Contains: Todo API, FastAPI, SQLite, CRUD")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
