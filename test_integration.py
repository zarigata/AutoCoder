#!/usr/bin/env python3
"""
Integration Test Script
Tests AutoCoder with real Ollama LLM and creates a test project.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

async def test_ollama_connection():
    """Test Ollama connection."""
    print("\n" + "="*80)
    print("TEST 1: Ollama Connection")
    print("="*80)
    
    try:
        from app.llm.ollama import OllamaClient
        from app.llm.base import LLMRequest
        
        client = OllamaClient()
        
        request = LLMRequest(
            prompt="Say 'Hello from AutoCoder!' and nothing else.",
            model="qwen2.5-coder:1.5b",
            max_tokens=50
        )
        
        print("📡 Connecting to Ollama...")
        response = await client.generate(request)
        
        print(f"✅ Ollama connection successful!")
        print(f"   Model: {response.model}")
        print(f"   Response: {response.content[:100]}")
        print(f"   Tokens: {response.tokens_used}")
        print(f"   Cost: ${response.cost:.4f}")
        
        return True
        
    except Exception as e:
        print(f"❌ Ollama connection failed: {e}")
        print("   Make sure Ollama is running: ollama serve")
        print("   And model is pulled: ollama pull qwen2.5-coder:1.5b")
        return False


async def test_gemini_connection():
    """Test Gemini connection (if API key available)."""
    print("\n" + "="*80)
    print("TEST 2: Gemini Connection")
    print("="*80)
    
    try:
        from app.llm.gemini import GeminiClient
        from app.llm.base import LLMRequest
        
        # Check if API key is available
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            print("⚠️  Gemini API key not found in environment")
            print("   Set GEMINI_API_KEY to test Gemini integration")
            return None
        
        client = GeminiClient()
        
        request = LLMRequest(
            prompt="Say 'Hello from AutoCoder!' and nothing else.",
            model="gemini-pro",
            max_tokens=50
        )
        
        print("📡 Connecting to Gemini...")
        response = await client.generate(request)
        
        print(f"✅ Gemini connection successful!")
        print(f"   Model: {response.model}")
        print(f"   Response: {response.content[:100]}")
        print(f"   Tokens: {response.tokens_used}")
        print(f"   Cost: ${response.cost:.4f}")
        
        return True
        
    except Exception as e:
        print(f"❌ Gemini connection failed: {e}")
        return False


async def test_database_initialization():
    """Test database initialization."""
    print("\n" + "="*80)
    print("TEST 3: Database Initialization")
    print("="*80)
    
    try:
        from app.storage.database import init_db, get_session
        
        print("🗄️  Initializing database...")
        await init_db()
        
        print("✅ Database initialized successfully!")
        
        # Test session
        async with get_session() as session:
            print("✅ Database session working!")
        
        return True
        
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return False


async def test_agent_initialization():
    """Test that all agents can be initialized."""
    print("\n" + "="*80)
    print("TEST 4: Agent Initialization")
    print("="*80)
    
    try:
        from app.agents.planner import PlanningAgent
        from app.agents.coder import CoderAgent
        from app.agents.tester import TesterAgent
        from app.agents.debugger import DebuggerAgent
        from app.agents.researcher import ResearchAgent
        from app.agents.aftermath import AftermathAgent
        from app.agents.orchestrator import AgentOrchestrator
        
        agents = [
            ("Planning Agent", PlanningAgent),
            ("Coder Agent", CoderAgent),
            ("Tester Agent", TesterAgent),
            ("Debugger Agent", DebuggerAgent),
            ("Research Agent", ResearchAgent),
            ("Aftermath Agent", AftermathAgent),
        ]
        
        print("🤖 Initializing agents...")
        for name, AgentClass in agents:
            agent = AgentClass()
            print(f"   ✅ {name} initialized")
        
        orchestrator = AgentOrchestrator()
        print(f"   ✅ Agent Orchestrator initialized")
        
        print("✅ All agents initialized successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Agent initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_create_project():
    """Test creating a project via API."""
    print("\n" + "="*80)
    print("TEST 5: Project Creation")
    print("="*80)
    
    try:
        from app.storage.database import get_session
        from app.storage.models import Project
        
        project_data = {
            "name": "Todo API Test",
            "description": "Simple Todo API for testing AutoCoder",
            "requirements": """
Build a simple Todo API with FastAPI and SQLite.
Include CRUD operations for todos (Create, Read, Update, Delete).
Todo model should have: id, title, description, completed, created_at.
Include basic validation and JSON responses.
Keep it simple, around 200-300 lines total.
            """.strip(),
            "status": "planning"
        }
        
        print("📝 Creating test project...")
        
        async with get_session() as session:
            project = Project(**project_data)
            session.add(project)
            await session.commit()
            await session.refresh(project)
            
            print(f"✅ Project created successfully!")
            print(f"   ID: {project.id}")
            print(f"   Name: {project.name}")
            print(f"   Status: {project.status}")
            
            return project.id
        
    except Exception as e:
        print(f"❌ Project creation failed: {e}")
        import traceback
        traceback.print_exc()
        return None


async def test_plan_generation(project_id, use_ollama=True):
    """Test plan generation with real LLM."""
    print("\n" + "="*80)
    print("TEST 6: Plan Generation with Real LLM")
    print("="*80)
    
    try:
        from app.core.plan_generator import PlanGenerator
        from app.llm.router import LLMRouter
        from app.storage.database import get_session
        from app.storage.models import Project
        
        # Get project
        async with get_session() as session:
            result = await session.execute(
                f"SELECT * FROM projects WHERE id = {project_id}"
            )
            project = result.scalar_one_or_none()
            
            if not project:
                print(f"❌ Project {project_id} not found")
                return False
        
        print(f"📋 Generating plan for project: {project.name}")
        print(f"   Using: {'Ollama' if use_ollama else 'Gemini'}")
        
        # Initialize LLM router
        llm_router = LLMRouter()
        if use_ollama:
            llm_router.set_preferred_provider("ollama")
        
        # Generate plan
        generator = PlanGenerator(llm_router=llm_router)
        plan = await generator.generate_plan(project.requirements)
        
        print(f"✅ Plan generated successfully!")
        print(f"   Phases: {len(plan.get('phases', []))}")
        
        # Show plan summary
        for i, phase in enumerate(plan.get('phases', []), 1):
            print(f"   Phase {i}: {phase.get('name', 'Unknown')}")
            print(f"      Tasks: {len(phase.get('tasks', []))}")
        
        return True
        
    except Exception as e:
        print(f"❌ Plan generation failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all integration tests."""
    print("\n" + "🤖"*40)
    print("AutoCoder Integration Tests")
    print("Testing with Real LLMs (Ollama & Gemini)")
    print("🤖"*40)
    
    results = {}
    
    # Test 1: Ollama
    results['ollama'] = await test_ollama_connection()
    
    # Test 2: Gemini (optional)
    results['gemini'] = await test_gemini_connection()
    
    # Test 3: Database
    results['database'] = await test_database_initialization()
    
    # Test 4: Agents
    results['agents'] = await test_agent_initialization()
    
    # Test 5: Project Creation
    project_id = await test_create_project()
    results['project'] = project_id is not None
    
    # Test 6: Plan Generation (if Ollama works)
    if results['ollama'] and project_id:
        results['plan'] = await test_plan_generation(project_id, use_ollama=True)
    else:
        results['plan'] = False
        print("\n⚠️  Skipping plan generation (Ollama not available)")
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    total = len(results)
    passed = sum(1 for v in results.values() if v is True)
    failed = sum(1 for v in results.values() if v is False)
    skipped = sum(1 for v in results.values() if v is None)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result is True else ("❌ FAIL" if result is False else "⚠️  SKIP")
        print(f"   {status} - {test_name}")
    
    print(f"\nResults: {passed} passed, {failed} failed, {skipped} skipped out of {total} tests")
    
    if failed == 0:
        print("\n🎉 All critical tests passed!")
        return 0
    else:
        print(f"\n⚠️  {failed} test(s) failed")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
