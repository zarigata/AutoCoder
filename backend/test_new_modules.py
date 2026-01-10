"""
Test script for new modules (syntax and structure verification).
"""

import sys
import ast

def test_module_syntax(filepath):
    """Test if a module has valid Python syntax."""
    try:
        with open(filepath, 'r') as f:
            code = f.read()
        ast.parse(code)
        return True, "Syntax valid"
    except SyntaxError as e:
        return False, f"Syntax error: {e}"
    except Exception as e:
        return False, f"Error: {e}"

def test_module_structure(filepath):
    """Analyze module structure."""
    try:
        with open(filepath, 'r') as f:
            code = f.read()
        tree = ast.parse(code)

        classes = [node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
        functions = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]

        return {
            'classes': classes,
            'functions': functions,
            'class_count': len(classes),
            'function_count': len(functions),
        }
    except Exception as e:
        return {'error': str(e)}

# Test all new modules
modules_to_test = [
    'app/core/code_review.py',
    'app/core/self_healing.py',
    'app/testing/agent_testing.py',
    'app/deployment/cicd_generator.py',
    'app/deployment/iac_generator.py',
    'app/templates/project_templates.py',
]

print("=" * 60)
print("TESTING NEW MODULES")
print("=" * 60)
print()

all_passed = True

for module_path in modules_to_test:
    print(f"Testing: {module_path}")

    # Test syntax
    valid, message = test_module_syntax(module_path)
    if valid:
        print(f"  ✅ Syntax: {message}")
    else:
        print(f"  ❌ Syntax: {message}")
        all_passed = False
        continue

    # Test structure
    structure = test_module_structure(module_path)
    if 'error' in structure:
        print(f"  ❌ Structure: {structure['error']}")
        all_passed = False
    else:
        print(f"  ✅ Structure: {structure['class_count']} classes, {structure['function_count']} functions")
        if structure['classes']:
            print(f"     Classes: {', '.join(structure['classes'][:5])}")

    print()

print("=" * 60)
if all_passed:
    print("✅ ALL TESTS PASSED")
else:
    print("❌ SOME TESTS FAILED")
print("=" * 60)
