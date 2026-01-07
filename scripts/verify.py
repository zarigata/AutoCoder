#!/usr/bin/env python3
"""
Quick verification test - checks basic functionality without full integration.
"""

import sys
import os
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

def test_imports():
    """Test that all critical modules can be imported."""
    print("="*80)
    print("TEST: Module Imports")
    print("="*80)
    
    modules_to_test = [
        ("LLM Base", "app.llm.base", "LLMRequest"),
        ("LLM Ollama", "app.llm.ollama", "OllamaClient"),
        ("Agent Base", "app.agents.base", "BaseAgent"),
        ("Planning Agent", "app.agents.planner", "PlanningAgent"),
        ("Coder Agent", "app.agents.coder", "CoderAgent"),
        ("Task Manager", "app.core.task_manager", "TaskManager"),
        ("Database", "app.storage.database", "init_db"),
        ("Config", "app.config", "settings"),
    ]
    
    passed = 0
    failed = 0
    
    for name, module_path, class_name in modules_to_test:
        try:
            module = __import__(module_path, fromlist=[class_name])
            getattr(module, class_name)
            print(f"✅ {name}: {module_path}.{class_name}")
            passed += 1
        except Exception as e:
            print(f"❌ {name}: {e}")
            failed += 1
    
    print(f"\nResults: {passed} passed, {failed} failed")
    return failed == 0


def test_ollama_available():
    """Test if Ollama is running."""
    print("\n" + "="*80)
    print("TEST: Ollama Availability")
    print("="*80)
    
    try:
        import httpx
        response = httpx.get("http://localhost:11434/api/tags", timeout=2.0)
        if response.status_code == 200:
            models = response.json().get("models", [])
            print(f"✅ Ollama is running")
            print(f"   Available models: {len(models)}")
            for model in models[:5]:  # Show first 5
                print(f"      - {model.get('name', 'unknown')}")
            return True
        else:
            print(f"⚠️  Ollama responded with status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Ollama not accessible: {e}")
        print("   Start with: ollama serve")
        return False


def test_backend_structure():
    """Test that backend directory structure is correct."""
    print("\n" + "="*80)
    print("TEST: Backend Structure")
    print("="*80)
    
    required_dirs = [
        "backend/app",
        "backend/app/agents",
        "backend/app/llm",
        "backend/app/core",
        "backend/app/api",
        "backend/app/storage",
        "backend/tests",
    ]
    
    base_path = Path(__file__).parent
    passed = 0
    failed = 0
    
    for dir_path in required_dirs:
        full_path = base_path / dir_path
        if full_path.exists():
            print(f"✅ {dir_path}")
            passed += 1
        else:
            print(f"❌ {dir_path} - NOT FOUND")
            failed += 1
    
    print(f"\nResults: {passed} passed, {failed} failed")
    return failed == 0


def test_frontend_structure():
    """Test that frontend directory structure is correct."""
    print("\n" + "="*80)
    print("TEST: Frontend Structure")
    print("="*80)
    
    required_items = [
        ("frontend/package.json", "file"),
        ("frontend/src", "dir"),
        ("frontend/src/App.tsx", "file"),
        ("frontend/src/components", "dir"),
        ("frontend/src/store", "dir"),
        ("frontend/src/hooks", "dir"),
    ]
    
    base_path = Path(__file__).parent
    passed = 0
    failed = 0
    
    for item_path, item_type in required_items:
        full_path = base_path / item_path
        if full_path.exists():
            print(f"✅ {item_path}")
            passed += 1
        else:
            print(f"❌ {item_path} - NOT FOUND")
            failed += 1
    
    print(f"\nResults: {passed} passed, {failed} failed")
    return failed == 0


def test_test_project_structure():
    """Test that test_project directory is set up."""
    print("\n" + "="*80)
    print("TEST: Test Project Structure")
    print("="*80)
    
    base_path = Path(__file__).parent / "test_project"
    
    if not base_path.exists():
        print(f"❌ test_project directory not found")
        return False
    
    required_dirs = ["workspace", "logs", "checkpoints"]
    passed = 0
    failed = 0
    
    for dir_name in required_dirs:
        dir_path = base_path / dir_name
        if dir_path.exists():
            print(f"✅ test_project/{dir_name}")
            passed += 1
        else:
            print(f"❌ test_project/{dir_name} - NOT FOUND")
            dir_path.mkdir(parents=True, exist_ok=True)
            print(f"   Created: test_project/{dir_name}")
            passed += 1
    
    print(f"\nResults: {passed} passed, {failed} failed")
    return True


def main():
    """Run all quick verification tests."""
    print("\n" + "🔍"*40)
    print("AutoCoder Quick Verification")
    print("🔍"*40 + "\n")
    
    results = {
        "Backend Structure": test_backend_structure(),
        "Frontend Structure": test_frontend_structure(),
        "Test Project Setup": test_test_project_structure(),
        "Module Imports": test_imports(),
        "Ollama Availability": test_ollama_available(),
    }
    
    # Summary
    print("\n" + "="*80)
    print("VERIFICATION SUMMARY")
    print("="*80)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    print(f"\n{passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All verification tests passed!")
        print("\nNext steps:")
        print("1. Start backend: cd backend && python -m app.main")
        print("2. Start frontend: cd frontend && npm run dev")
        print("3. Open browser: http://localhost:5173")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        print("Fix the issues above before proceeding.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
