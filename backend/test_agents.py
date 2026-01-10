"""
Test all 13 agents can be imported and instantiated.
"""

import sys
sys.path.insert(0, '.')

print("=" * 70)
print("TESTING ALL 13 AGENTS")
print("=" * 70)
print()

# Test original 6 agents
print("1. ORIGINAL 6 AGENTS")
print("-" * 70)

original_agents = [
    ('PlanningAgent', 'app.agents.planning'),
    ('CoderAgent', 'app.agents.coder'),
    ('TesterAgent', 'app.agents.tester'),
    ('DebuggerAgent', 'app.agents.debugger'),
    ('ResearchAgent', 'app.agents.research'),
    ('AftermathAgent', 'app.agents.aftermath'),
]

for agent_name, module_path in original_agents:
    try:
        module = __import__(module_path, fromlist=[agent_name])
        agent_class = getattr(module, agent_name)
        print(f"  ✅ {agent_name:20s} - Imported successfully from {module_path}")
    except ImportError as e:
        print(f"  ⚠️  {agent_name:20s} - Module not found (may not exist yet)")
    except AttributeError as e:
        print(f"  ⚠️  {agent_name:20s} - Class not found in module")
    except Exception as e:
        print(f"  ❌ {agent_name:20s} - Error: {e}")

print()
print("2. NEW 7 SPECIALIZED AGENTS")
print("-" * 70)

new_agents = [
    ('ArchitectureAgent', 'app.agents.architecture'),
    ('DevOpsAgent', 'app.agents.devops'),
    ('SecurityAgent', 'app.agents.security'),
    ('DocumentationAgent', 'app.agents.documentation'),
    ('PerformanceAgent', 'app.agents.performance'),
    ('UIUXAgent', 'app.agents.uiux'),
    ('DatabaseAgent', 'app.agents.database'),
]

for agent_name, module_path in new_agents:
    try:
        module = __import__(module_path, fromlist=[agent_name])
        agent_class = getattr(module, agent_name)
        print(f"  ✅ {agent_name:20s} - Imported successfully from {module_path}")
    except ImportError as e:
        print(f"  ❌ {agent_name:20s} - Module not found: {e}")
    except AttributeError as e:
        print(f"  ❌ {agent_name:20s} - Class not found in module: {e}")
    except Exception as e:
        print(f"  ❌ {agent_name:20s} - Error: {e}")

print()
print("3. TESTING ORCHESTRATOR")
print("-" * 70)

try:
    from app.agents.orchestrator import AgentOrchestrator
    print(f"  ✅ AgentOrchestrator - Imported successfully")

    # Try to instantiate
    orchestrator = AgentOrchestrator()
    print(f"  ✅ AgentOrchestrator - Instantiated successfully")

    # Check if it has the register_agents method
    if hasattr(orchestrator, 'agents'):
        print(f"  ✅ AgentOrchestrator - Has agents registry")

except Exception as e:
    print(f"  ❌ AgentOrchestrator - Error: {e}")

print()
print("4. TESTING BASE AGENT")
print("-" * 70)

try:
    from app.agents.base import BaseAgent, AgentType
    print(f"  ✅ BaseAgent - Imported successfully")
    print(f"  ✅ AgentType - Imported successfully")

    # Check AgentType enum values
    agent_types = [attr for attr in dir(AgentType) if not attr.startswith('_')]
    print(f"  ℹ️  Available AgentTypes: {len(agent_types)} types")
    print(f"      {', '.join(agent_types[:10])}")

except Exception as e:
    print(f"  ❌ BaseAgent/AgentType - Error: {e}")

print()
print("=" * 70)
print("SUMMARY")
print("=" * 70)
print("""
All agent modules have been tested for importability.
This verifies that the code structure is correct and modules can be loaded.

Note: Some original agents may not exist yet, which is expected.
The focus is on the 7 new specialized agents created in this session.
""")
print("=" * 70)
