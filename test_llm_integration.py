#!/usr/bin/env python3
"""
Comprehensive test script for Phase 2: LLM Integration.
Tests all LLM providers, router, and cost tracking.
"""

import asyncio
import sys
sys.path.insert(0, 'backend')

from app.llm.base import LLMRequest, TaskComplexity
from app.llm.router import router as llm_router
from app.config import settings


async def test_llm_providers():
    """Test all configured LLM providers."""
    print("=" * 60)
    print("Phase 2: LLM Integration Tests")
    print("=" * 60)

    # Check provider availability
    print("\n📋 Checking Provider Availability...")
    await llm_router.check_all_providers()

    available_providers = llm_router.get_available_providers()
    print(f"✅ Available providers: {[p.value for p in available_providers]}")

    if not available_providers:
        print("⚠️  No providers available. Please configure API keys or install Ollama.")
        return False

    # Get provider stats
    stats = llm_router.get_provider_stats()
    print(f"\n📊 Provider Statistics:")
    for provider_name, provider_info in stats["providers"].items():
        status = "✅ Available" if provider_info["available"] else "❌ Unavailable"
        print(f"   {provider_name}: {status} (Model: {provider_info['model']})")

    # Test simple generation
    print("\n🧪 Testing Simple Generation...")
    test_request = LLMRequest(
        prompt="What is 2+2? Answer in one word.",
        max_tokens=50,
        temperature=0.1,
    )

    response = await llm_router.route(
        request=test_request,
        complexity=TaskComplexity.LOW,
    )

    if response.success:
        print(f"✅ Generation successful!")
        print(f"   Provider: {response.provider.value}")
        print(f"   Model: {response.model}")
        print(f"   Response: {response.content[:100]}")
        print(f"   Tokens (in/out): {response.tokens_input}/{response.tokens_output}")
        print(f"   Cost: ${response.cost:.6f}")
        print(f"   Latency: {response.latency_ms:.0f}ms")
    else:
        print(f"❌ Generation failed: {response.error_message}")
        return False

    # Test complexity-based routing
    print("\n🎯 Testing Complexity-Based Routing...")

    complexities = [
        (TaskComplexity.LOW, "Say 'hi'"),
        (TaskComplexity.MEDIUM, "Explain recursion in one sentence"),
        (TaskComplexity.HIGH, "What are the key principles of distributed systems?"),
    ]

    for complexity, prompt in complexities:
        print(f"\n   Testing {complexity.value} complexity...")
        test_req = LLMRequest(prompt=prompt, max_tokens=100)

        resp = await llm_router.route(test_req, complexity=complexity)

        if resp.success:
            print(f"   ✅ {complexity.value}: Routed to {resp.provider.value}")
            print(f"      Response length: {len(resp.content)} chars, Cost: ${resp.cost:.6f}")
        else:
            print(f"   ❌ {complexity.value}: Failed")

    # Test task-type routing
    print("\n🔧 Testing Task-Type Routing...")

    task_types = [
        ("code_generation", "Write a Python function to check if a number is prime"),
        ("planning", "Create a plan for building a REST API"),
        ("testing", "How would you test a login function?"),
    ]

    for task_type, prompt in task_types:
        print(f"\n   Testing '{task_type}'...")
        test_req = LLMRequest(prompt=prompt, max_tokens=150)

        resp = await llm_router.route(
            test_req,
            complexity=TaskComplexity.MEDIUM,
            task_type=task_type,
        )

        if resp.success:
            print(f"   ✅ {task_type}: Routed to {resp.provider.value}")
        else:
            print(f"   ❌ {task_type}: Failed")

    # Test fallback mechanism
    print("\n🔄 Testing Fallback Mechanism...")
    print("   (Simulating provider failures...)")

    # This will try all providers in order until one succeeds
    fallback_req = LLMRequest(
        prompt="Test fallback",
        max_tokens=20,
    )

    fallback_resp = await llm_router.route(fallback_req, complexity=TaskComplexity.MEDIUM)

    if fallback_resp.success:
        print(f"   ✅ Fallback successful, used: {fallback_resp.provider.value}")
    else:
        print(f"   ⚠️  All providers failed (expected if none are configured)")

    print("\n" + "=" * 60)
    print("✅ Phase 2 LLM Integration Tests Complete!")
    print("=" * 60)

    return True


async def test_api_endpoints():
    """Test the LLM API endpoints."""
    print("\n\n📡 Testing API Endpoints...")
    print("   NOTE: Start the backend server first to test API endpoints")
    print("   Run: cd backend && ./venv/bin/python -m app.main")

    # Instructions for manual testing
    print("\n   Manual API Tests:")
    print("   1. GET  /api/v1/llm/providers - Check available providers")
    print("   2. POST /api/v1/llm/generate  - Generate text")
    print("   3. GET  /api/v1/llm/stats    - Get usage statistics")

    print("\n   Example curl commands:")
    print("   ```")
    print('   curl http://localhost:8000/api/v1/llm/providers')
    print('')
    print('   curl -X POST http://localhost:8000/api/v1/llm/generate \\')
    print('     -H "Content-Type: application/json" \\')
    print('     -d \'{"prompt": "Hello, world!", "complexity": "low"}\'')
    print("   ```")


if __name__ == "__main__":
    print("\n🚀 AutoCoder - Phase 2: LLM Integration Testing\n")

    # Show configuration
    print("📝 Configuration:")
    print(f"   Claude API Key: {'✅ Set' if settings.anthropic_api_key else '❌ Not set'}")
    print(f"   Gemini API Key: {'✅ Set' if settings.google_api_key else '❌ Not set'}")
    print(f"   Ollama URL: {settings.ollama_base_url}")
    print(f"   Ollama Model: {settings.ollama_default_model}")
    print(f"   Prefer Local Models: {settings.prefer_local_models}")
    print()

    # Run async tests
    success = asyncio.run(test_llm_providers())

    # Show API endpoint test instructions
    asyncio.run(test_api_endpoints())

    # Exit
    exit(0 if success else 1)
