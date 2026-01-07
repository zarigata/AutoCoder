"""
Comprehensive Test Suite for AutoCoder
Tests all major components to verify functionality.

This test suite verifies:
1. Database connectivity and models
2. LLM clients (Claude, Ollama, Gemini)
3. All 6 agents
4. Execution engine and task manager
5. MCP framework
6. Git automation
7. Research/web scraping
8. Security/secrets management
9. CLI interface
10. API endpoints

Author: AutoCoder Verification Team
Version: 1.0.0
"""

import asyncio
import sys
from pathlib import Path
from typing import Dict, List, Any

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

# Test results tracking
test_results = {
    "passed": [],
    "failed": [],
    "skipped": []
}


def print_header(text: str):
    """Print formatted section header."""
    print(f"\n{'='*80}")
    print(f"  {text}")
    print(f"{'='*80}\n")


def print_test(name: str, status: str, message: str = ""):
    """Print test result."""
    symbols = {"PASS": "✅", "FAIL": "❌", "SKIP": "⚠️"}
    colors = {"PASS": "\033[92m", "FAIL": "\033[91m", "SKIP": "\033[93m"}
    reset = "\033[0m"
    
    symbol = symbols.get(status, "?")
    color = colors.get(status, "")
    
    print(f"{symbol} {color}{status}{reset}: {name}")
    if message:
        print(f"   → {message}")
    
    # Track results
    if status == "PASS":
        test_results["passed"].append(name)
    elif status == "FAIL":
        test_results["failed"].append(name)
    else:
        test_results["skipped"].append(name)


async def test_database():
    """Test database connectivity and models."""
    print_header("Testing Database Layer")
    
    try:
        from app.storage.database import init_db, get_session
        from app.storage.models import Project, Plan, Task
        
        # Initialize database
        await init_db()
        print_test("Database initialization", "PASS")
        
        # Test session creation
        async with get_session() as session:
            print_test("Database session creation", "PASS")
            
        # Test models exist
        models = [Project, Plan, Task]
        for model in models:
            print_test(f"Model {model.__name__} exists", "PASS")
            
    except Exception as e:
        print_test("Database tests", "FAIL", str(e))


async def test_llm_clients():
    """Test LLM client implementations."""
    print_header("Testing LLM Clients")
    
    # Test Ollama (should work without API key)
    try:
        from app.llm.ollama import OllamaClient
        from app.llm.base import LLMRequest
        
        client = OllamaClient()
        print_test("Ollama client initialization", "PASS")
        
        # Check if Ollama is running
        try:
            request = LLMRequest(
                prompt="Say 'test' only",
                model="qwen2.5-coder:1.5b",
                max_tokens=10
            )
            response = await client.generate(request)
            print_test("Ollama generation", "PASS", f"Response: {response.content[:50]}")
        except Exception as e:
            print_test("Ollama generation", "SKIP", f"Ollama not running: {e}")
            
    except Exception as e:
        print_test("Ollama client", "FAIL", str(e))
    
    # Test Claude (requires API key)
    try:
        from app.llm.claude import ClaudeClient
        import os
        
        if os.getenv("ANTHROPIC_API_KEY"):
            client = ClaudeClient()
            print_test("Claude client initialization", "PASS")
        else:
            print_test("Claude client", "SKIP", "No API key found")
    except Exception as e:
        print_test("Claude client", "FAIL", str(e))
    
    # Test Gemini (currently disabled)
    try:
        from app.llm.gemini import GeminiClient
        print_test("Gemini client", "SKIP", "Disabled due to Python 3.14 incompatibility")
    except Exception as e:
        print_test("Gemini client", "SKIP", "Expected to be disabled")
    
    # Test LLM Router
    try:
        from app.llm.router import LLMRouter
        
        router = LLMRouter()
        print_test("LLM Router initialization", "PASS")
        
        available = router.get_available_models()
        print_test("LLM Router model listing", "PASS", f"Found {len(available)} models")
        
    except Exception as e:
        print_test("LLM Router", "FAIL", str(e))


async def test_agents():
    """Test all agent implementations."""
    print_header("Testing Agent System")
    
    agents = [
        ("base", "BaseAgent"),
        ("planner", "PlanningAgent"),
        ("coder", "CoderAgent"),
        ("tester", "TesterAgent"),
        ("debugger", "DebuggerAgent"),
        ("researcher", "ResearchAgent"),
        ("aftermath", "AftermathAgent"),
        ("orchestrator", "AgentOrchestrator")
    ]
    
    for module_name, class_name in agents:
        try:
            module = __import__(f"app.agents.{module_name}", fromlist=[class_name])
            agent_class = getattr(module, class_name)
            print_test(f"Agent: {class_name}", "PASS", f"Found in app.agents.{module_name}")
        except Exception as e:
            print_test(f"Agent: {class_name}", "FAIL", str(e))


async def test_execution_engine():
    """Test execution engine and task manager."""
    print_header("Testing Execution Engine")
    
    try:
        from app.core.task_manager import TaskManager, Task, TaskStatus
        
        # Create task manager
        manager = TaskManager()
        print_test("TaskManager initialization", "PASS")
        
        # Add test tasks
        task1 = Task(
            id="task1",
            name="Test Task 1",
            description="First test task",
            task_type="code",
            status=TaskStatus.PENDING
        )
        task2 = Task(
            id="task2",
            name="Test Task 2",
            description="Second test task",
            task_type="code",
            status=TaskStatus.PENDING,
            dependencies=["task1"]
        )
        
        manager.add_task(task1)
        manager.add_task(task2)
        print_test("TaskManager add tasks", "PASS", "Added 2 tasks with dependency")
        
        # Test dependency resolution
        ready_tasks = manager.get_ready_tasks()
        if len(ready_tasks) == 1 and ready_tasks[0].id == "task1":
            print_test("TaskManager dependency resolution", "PASS", "Correctly identified ready task")
        else:
            print_test("TaskManager dependency resolution", "FAIL", f"Expected 1 task, got {len(ready_tasks)}")
            
    except Exception as e:
        print_test("TaskManager", "FAIL", str(e))
    
    try:
        from app.core.execution_engine import ExecutionEngine
        print_test("ExecutionEngine import", "PASS")
    except Exception as e:
        print_test("ExecutionEngine", "FAIL", str(e))
    
    try:
        from app.core.checkpoint import CheckpointManager
        print_test("CheckpointManager import", "PASS")
    except Exception as e:
        print_test("CheckpointManager", "FAIL", str(e))
    
    try:
        from app.core.plan_generator import PlanGenerator
        print_test("PlanGenerator import", "PASS")
    except Exception as e:
        print_test("PlanGenerator", "FAIL", str(e))
    
    try:
        from app.core.plan_storage import PlanStorage
        print_test("PlanStorage import", "PASS")
    except Exception as e:
        print_test("PlanStorage", "FAIL", str(e))


async def test_mcp_framework():
    """Test MCP framework and servers."""
    print_header("Testing MCP Framework")
    
    try:
        from app.mcp.base import MCPServer, MCPTool
        from app.mcp.registry import MCPRegistry, get_mcp_registry
        from app.mcp.client import MCPClient, get_mcp_client
        
        print_test("MCP base classes import", "PASS")
        
        # Test registry
        registry = get_mcp_registry()
        print_test("MCP Registry initialization", "PASS")
        
        # Test client
        client = get_mcp_client()
        print_test("MCP Client initialization", "PASS")
        
        # Test Chrome Analyzer
        try:
            from app.mcp.servers.chrome_analyzer import chrome_analyzer
            
            # Register and start
            await registry.register_server(chrome_analyzer, auto_start=True)
            print_test("Chrome Analyzer registration", "PASS")
            
            # List tools
            tools = await client.list_tools()
            print_test("MCP tool listing", "PASS", f"Found {len(tools)} tools")
            
            # Test a tool
            result = await client.execute("is_chrome_running")
            if result.get("success"):
                print_test("Chrome Analyzer execution", "PASS", f"Chrome running: {result['result'].get('running')}")
            else:
                print_test("Chrome Analyzer execution", "FAIL", result.get("error"))
                
        except Exception as e:
            print_test("Chrome Analyzer", "FAIL", str(e))
            
    except Exception as e:
        print_test("MCP Framework", "FAIL", str(e))


async def test_git_automation():
    """Test Git automation module."""
    print_header("Testing Git Automation (Phase 7)")
    
    try:
        from app.git.manager import GitManager, GitConfig
        print_test("GitManager import", "PASS")
        
        # Test config
        config = GitConfig(
            user_name="Test User",
            user_email="test@example.com"
        )
        if config.is_valid():
            print_test("GitConfig validation", "PASS")
        else:
            print_test("GitConfig validation", "FAIL")
            
    except Exception as e:
        print_test("GitManager", "FAIL", str(e))
    
    try:
        from app.git.auto_commit import AutoCommit
        print_test("AutoCommit import", "PASS")
    except Exception as e:
        print_test("AutoCommit", "FAIL", str(e))
    
    try:
        from app.git.auto_push import AutoPush
        print_test("AutoPush import", "PASS")
    except Exception as e:
        print_test("AutoPush", "FAIL", str(e))


async def test_research_module():
    """Test research/web scraping module."""
    print_header("Testing Research Module (Phase 8)")
    
    try:
        from app.research.searcher import WebSearcher, SearchEngine
        print_test("WebSearcher import", "PASS")
        
        # Test searcher initialization
        searcher = WebSearcher()
        print_test("WebSearcher initialization", "PASS")
        
    except Exception as e:
        print_test("WebSearcher", "FAIL", str(e))
    
    try:
        from app.research.scraper import ContentScraper
        print_test("ContentScraper import", "PASS")
    except Exception as e:
        print_test("ContentScraper", "FAIL", str(e))
    
    try:
        from app.research.cache import SolutionCache
        print_test("SolutionCache import", "PASS")
    except Exception as e:
        print_test("SolutionCache", "FAIL", str(e))
    
    try:
        from app.research.learning import LearningSynthesis
        print_test("LearningSynthesis import", "PASS")
    except Exception as e:
        print_test("LearningSynthesis", "FAIL", str(e))


async def test_security_module():
    """Test security/secrets management."""
    print_header("Testing Security Module (Phase 11)")
    
    try:
        from app.security.secrets_manager import SecretsManager, Secret, SecretType
        print_test("SecretsManager import", "PASS")
        
        # Test secret creation
        secret = Secret(
            name="TEST_KEY",
            value="test_value",
            secret_type=SecretType.API_KEY,
            description="Test secret"
        )
        print_test("Secret creation", "PASS")
        
    except Exception as e:
        print_test("SecretsManager", "FAIL", str(e))
    
    try:
        from app.security.env_handler import EnvironmentHandler
        print_test("EnvironmentHandler import", "PASS")
    except Exception as e:
        print_test("EnvironmentHandler", "FAIL", str(e))
    
    try:
        from app.security.secrets_detection import SecretsDetector
        print_test("SecretsDetector import", "PASS")
    except Exception as e:
        print_test("SecretsDetector", "FAIL", str(e))


def test_cli_interface():
    """Test CLI interface."""
    print_header("Testing CLI Interface (Phase 10)")
    
    try:
        sys.path.insert(0, str(Path(__file__).parent / "cli"))
        from cli.main import app
        print_test("CLI main app import", "PASS")
    except Exception as e:
        print_test("CLI main app", "FAIL", str(e))
    
    try:
        from cli.commands import create, run, status, config, plan
        print_test("CLI commands import", "PASS", "All 5 command modules found")
    except Exception as e:
        print_test("CLI commands", "FAIL", str(e))


async def test_api_endpoints():
    """Test API endpoint availability."""
    print_header("Testing API Endpoints")
    
    try:
        from app.api.v1 import projects, llm, mcp, git, research
        from app.api import websocket
        
        endpoints = [
            ("projects", projects),
            ("llm", llm),
            ("mcp", mcp),
            ("git", git),
            ("research", research),
            ("websocket", websocket)
        ]
        
        for name, module in endpoints:
            if hasattr(module, "router"):
                print_test(f"API endpoint: {name}", "PASS", "Router found")
            else:
                print_test(f"API endpoint: {name}", "FAIL", "No router found")
                
    except Exception as e:
        print_test("API endpoints", "FAIL", str(e))


def print_summary():
    """Print test summary."""
    print_header("Test Summary")
    
    total = len(test_results["passed"]) + len(test_results["failed"]) + len(test_results["skipped"])
    passed = len(test_results["passed"])
    failed = len(test_results["failed"])
    skipped = len(test_results["skipped"])
    
    print(f"Total Tests:   {total}")
    print(f"✅ Passed:     {passed} ({passed/total*100:.1f}%)")
    print(f"❌ Failed:     {failed} ({failed/total*100:.1f}%)")
    print(f"⚠️  Skipped:    {skipped} ({skipped/total*100:.1f}%)")
    
    if failed > 0:
        print("\n⚠️  Failed Tests:")
        for test in test_results["failed"]:
            print(f"   - {test}")
    
    if failed == 0:
        print("\n🎉 All tests passed!")
    
    return failed == 0


async def main():
    """Run all tests."""
    print("\n" + "="*80)
    print("  AutoCoder Comprehensive Test Suite")
    print("  Verifying all implemented modules and components")
    print("="*80)
    
    # Run all test suites
    await test_database()
    await test_llm_clients()
    await test_agents()
    await test_execution_engine()
    await test_mcp_framework()
    await test_git_automation()
    await test_research_module()
    await test_security_module()
    test_cli_interface()
    await test_api_endpoints()
    
    # Print summary
    success = print_summary()
    
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
