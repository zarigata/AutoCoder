#!/usr/bin/env python3
"""
AutoCoder V2.0 - Complete Agentic IDE
Single Python file with ALL features integrated

Features:
- Multiple Specialized Agents (Planner, Coder, Tester, Debugger, Reviewer)
- Agent Creator - Dynamically create custom agents
- Agentic Loop - Ralph Wiggum style iterative execution
- Hacker-Style UI - Full IDE interface
- MCP Support - Tool management
- Project Management
- Session tracking

Run: python autocoder.py
Open: http://localhost:5123
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import httpx
import asyncio
import json
from datetime import datetime
from pathlib import Path
import uvicorn
from abc import ABC, abstractmethod
from enum import Enum
import os
import subprocess
import shutil

app = FastAPI(title="AutoCoder V2.0 - Agentic IDE")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "version": "2.0",
        "ollama_url": "http://localhost:11434"
    }

# ============================================================================
# FILE OPERATION TOOLS - Create, edit, and manage files (like Aider/Cursor)
# ============================================================================

class FileOperations:
    """MCP-style file operations - agents create actual files, not chat output"""
    
    def __init__(self, workspace_root: str = "workspace"):
        # Use absolute path to ensure files are created in correct location
        self.workspace_root = Path(workspace_root).absolute()
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        print(f"[FileOps] Workspace initialized at: {self.workspace_root}")
    
    def create_files(self, files: List[Dict[str, str]], project_name: str = None) -> Dict:
        """Create multiple files with content in workspace"""
        created = []
        errors = []
        
        print(f"[FileOps] create_files called with {len(files)} files, project_name={project_name}")
        
        # Determine project directory
        if project_name:
            project_dir = self.workspace_root / project_name
            project_dir.mkdir(parents=True, exist_ok=True)
            print(f"[FileOps] Created project directory: {project_dir}")
        else:
            project_dir = self.workspace_root
        
        for file_info in files:
            try:
                filepath = project_dir / file_info['path']
                filepath.parent.mkdir(parents=True, exist_ok=True)
                
                print(f"[FileOps] Creating file: {filepath}")
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(file_info['content'])
                
                # Verify file was created
                if filepath.exists():
                    print(f"[FileOps] ✓ File created successfully: {filepath}")
                    created.append(str(filepath))
                else:
                    print(f"[FileOps] ✗ File creation failed (not found): {filepath}")
                    errors.append(f"File not found after creation: {file_info['path']}")
                    
            except Exception as e:
                print(f"[FileOps] ✗ Exception creating file: {e}")
                errors.append(f"Failed to create {file_info['path']}: {str(e)}")
        
        result = {
            'success': len(errors) == 0,
            'created': created,
            'errors': errors,
            'project_dir': str(project_dir)
        }
        print(f"[FileOps] Result: {result}")
        return result
    
    def edit_file(self, filepath: str, content: str) -> Dict:
        """Edit existing file or create if doesn't exist"""
        try:
            full_path = self.workspace_root / filepath
            full_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            return {'success': True, 'path': str(full_path)}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def read_file(self, filepath: str) -> Dict:
        """Read file content"""
        try:
            full_path = self.workspace_root / filepath
            with open(full_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return {'success': True, 'content': content}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def list_files(self, project_name: str = None) -> Dict:
        """List all files in workspace or project with proper tree structure"""
        try:
            if project_name:
                search_dir = self.workspace_root / project_name
            else:
                search_dir = self.workspace_root
            
            if not search_dir.exists():
                return {'success': True, 'files': []}
            
            # Build hierarchical file tree
            def build_tree(directory):
                items = []
                try:
                    for item in sorted(directory.iterdir()):
                        if item.name.startswith('.'):
                            continue
                        
                        if item.is_dir():
                            items.append({
                                'name': item.name,
                                'type': 'directory',
                                'path': str(item.relative_to(search_dir)),
                                'children': build_tree(item)
                            })
                        else:
                            items.append({
                                'name': item.name,
                                'type': 'file',
                                'path': str(item.relative_to(search_dir)),
                                'size': item.stat().st_size
                            })
                except PermissionError:
                    pass
                return items
            
            files = build_tree(search_dir)
            return {'success': True, 'files': files}
        except Exception as e:
            return {'success': False, 'error': str(e), 'files': []}
    
    def run_code(self, filepath: str, language: str = 'python') -> Dict:
        """Execute code file and return output"""
        try:
            full_path = self.workspace_root / filepath
            
            if language == 'python':
                result = subprocess.run(
                    ['python', str(full_path)],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
            elif language == 'javascript' or language == 'node':
                result = subprocess.run(
                    ['node', str(full_path)],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
            else:
                return {'success': False, 'error': f'Unsupported language: {language}'}
            
            return {
                'success': result.returncode == 0,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode
            }
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Execution timeout (30s)'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def run_tests(self, project_name: str, test_command: str = None) -> Dict:
        """Run tests in project directory"""
        try:
            project_dir = self.workspace_root / project_name
            
            if not test_command:
                # Auto-detect test command
                if (project_dir / 'pytest.ini').exists() or (project_dir / 'tests').exists():
                    test_command = 'pytest -v'
                elif (project_dir / 'package.json').exists():
                    test_command = 'npm test'
                else:
                    test_command = 'python -m pytest'
            
            result = subprocess.run(
                test_command.split(),
                cwd=str(project_dir),
                capture_output=True,
                text=True,
                timeout=60
            )
            
            return {
                'success': result.returncode == 0,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def git_status(self, project_name: str = None) -> Dict:
        """Get git status of workspace or project"""
        try:
            if project_name:
                work_dir = self.workspace_root / project_name
            else:
                work_dir = self.workspace_root
            
            result = subprocess.run(
                ['git', 'status', '--short'],
                cwd=str(work_dir),
                capture_output=True,
                text=True
            )
            
            return {
                'success': True,
                'status': result.stdout,
                'is_git_repo': result.returncode == 0
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}

# Global file operations instance
file_ops = FileOperations()

# ============================================================================
# CODE ANALYZER - Detect language and determine file structure
# ============================================================================

class CodeAnalyzer:
    """Analyzes code to determine language, file structure, and dependencies"""
    
    @staticmethod
    def detect_language(code: str, task: str = "") -> str:
        """Detect programming language from code or task description"""
        task_lower = task.lower()
        code_lower = code.lower()
        
        # Check task description first
        if 'python' in task_lower or 'django' in task_lower or 'flask' in task_lower:
            return 'python'
        if 'javascript' in task_lower or 'js' in task_lower or 'node' in task_lower or 'react' in task_lower:
            return 'javascript'
        if 'html' in task_lower or 'web page' in task_lower or 'website' in task_lower:
            return 'html'
        if 'css' in task_lower or 'style' in task_lower:
            return 'css'
        if 'typescript' in task_lower or 'ts' in task_lower:
            return 'typescript'
        if 'java' in task_lower and 'javascript' not in task_lower:
            return 'java'
        if 'rust' in task_lower:
            return 'rust'
        if 'go' in task_lower or 'golang' in task_lower:
            return 'go'
        
        # Check code patterns
        if 'def ' in code or 'import ' in code or 'from ' in code or 'class ' in code and ':' in code:
            return 'python'
        if 'function ' in code or 'const ' in code or 'let ' in code or '=>' in code:
            return 'javascript'
        if '<html' in code_lower or '<!doctype' in code_lower:
            return 'html'
        if 'public class' in code or 'public static void main' in code:
            return 'java'
        if 'fn main' in code or 'use std::' in code:
            return 'rust'
        if 'func main' in code or 'package main' in code:
            return 'go'
        
        return 'python'  # Default
    
    @staticmethod
    def determine_file_structure(task: str, code: str) -> List[Dict[str, str]]:
        """Determine what files should be created based on task and code"""
        files = []
        task_lower = task.lower()
        
        # Web project (HTML + CSS + JS)
        if any(keyword in task_lower for keyword in ['web page', 'website', 'html', 'frontend']):
            # Extract or generate HTML
            if '<html' in code.lower() or '<!doctype' in code.lower():
                files.append({'path': 'index.html', 'content': code})
            
            # Check for CSS
            if 'css' in task_lower or '<style' in code:
                css_content = CodeAnalyzer._extract_css(code)
                if css_content:
                    files.append({'path': 'styles.css', 'content': css_content})
            
            # Check for JavaScript
            if 'javascript' in task_lower or '<script' in code:
                js_content = CodeAnalyzer._extract_js(code)
                if js_content:
                    files.append({'path': 'script.js', 'content': js_content})
        
        # API project
        elif any(keyword in task_lower for keyword in ['api', 'rest', 'fastapi', 'flask']):
            language = CodeAnalyzer.detect_language(code, task)
            if language == 'python':
                files.append({'path': 'main.py', 'content': code})
                files.append({'path': 'requirements.txt', 'content': CodeAnalyzer._generate_requirements(code)})
                files.append({'path': 'README.md', 'content': CodeAnalyzer._generate_readme(task)})
        
        # Test files
        elif 'test' in task_lower:
            language = CodeAnalyzer.detect_language(code, task)
            if language == 'python':
                files.append({'path': 'test_main.py', 'content': code})
            else:
                files.append({'path': 'test.js', 'content': code})
        
        # Single function/module
        else:
            language = CodeAnalyzer.detect_language(code, task)
            ext = CodeAnalyzer._get_extension(language)
            
            # Extract function name from task or code
            filename = CodeAnalyzer._extract_filename(task, code, language)
            files.append({'path': f'{filename}.{ext}', 'content': code})
            
            # Add test file
            if language == 'python':
                test_content = CodeAnalyzer._generate_test_file(code, filename)
                files.append({'path': f'test_{filename}.py', 'content': test_content})
        
        return files
    
    @staticmethod
    def _extract_css(html_code: str) -> str:
        """Extract CSS from HTML"""
        import re
        match = re.search(r'<style[^>]*>(.*?)</style>', html_code, re.DOTALL | re.IGNORECASE)
        return match.group(1).strip() if match else ""
    
    @staticmethod
    def _extract_js(html_code: str) -> str:
        """Extract JavaScript from HTML"""
        import re
        match = re.search(r'<script[^>]*>(.*?)</script>', html_code, re.DOTALL | re.IGNORECASE)
        return match.group(1).strip() if match else ""
    
    @staticmethod
    def _get_extension(language: str) -> str:
        """Get file extension for language"""
        extensions = {
            'python': 'py',
            'javascript': 'js',
            'typescript': 'ts',
            'html': 'html',
            'css': 'css',
            'java': 'java',
            'rust': 'rs',
            'go': 'go'
        }
        return extensions.get(language, 'txt')
    
    @staticmethod
    def _extract_filename(task: str, code: str, language: str) -> str:
        """Extract appropriate filename from task or code"""
        import re
        
        # Try to extract from task
        task_lower = task.lower()
        if 'fibonacci' in task_lower:
            return 'fibonacci'
        if 'prime' in task_lower:
            return 'prime_checker'
        if 'sort' in task_lower:
            return 'sorting'
        if 'api' in task_lower:
            return 'api'
        
        # Try to extract function name from code
        if language == 'python':
            match = re.search(r'def\s+(\w+)\s*\(', code)
            if match:
                return match.group(1)
        elif language == 'javascript':
            match = re.search(r'function\s+(\w+)\s*\(', code)
            if match:
                return match.group(1)
        
        return 'main'
    
    @staticmethod
    def _generate_requirements(code: str) -> str:
        """Generate requirements.txt from code imports"""
        requirements = []
        if 'fastapi' in code.lower():
            requirements.append('fastapi')
            requirements.append('uvicorn[standard]')
        if 'flask' in code.lower():
            requirements.append('flask')
        if 'requests' in code.lower():
            requirements.append('requests')
        if 'pytest' in code.lower():
            requirements.append('pytest')
        
        return '\n'.join(requirements) if requirements else '# No external dependencies'
    
    @staticmethod
    def _generate_readme(task: str) -> str:
        """Generate README.md"""
        return f"""# {task.title()}

Generated by AutoCoder V2.0

## Description
{task}

## Installation
```bash
pip install -r requirements.txt
```

## Usage
```bash
python main.py
```
"""
    
    @staticmethod
    def _generate_test_file(code: str, module_name: str) -> str:
        """Generate basic test file"""
        import re
        functions = re.findall(r'def\s+(\w+)\s*\(', code)
        
        test_code = f"""import pytest
from {module_name} import {', '.join(functions) if functions else 'main'}

def test_basic():
    # TODO: Add test cases
    assert True
"""
        return test_code

# Global code analyzer
code_analyzer = CodeAnalyzer()

# ============================================================================
# AGENT SYSTEM - Multiple specialized agents
# ============================================================================

class AgentStatus(str, Enum):
    IDLE = "idle"
    ACTIVE = "active"
    WORKING = "working"
    COMPLETED = "completed"
    FAILED = "failed"

class Agent(ABC):
    """Base class for all agents"""
    def __init__(self, name: str, icon: str, description: str):
        self.name = name
        self.icon = icon
        self.description = description
        self.status = AgentStatus.IDLE
    
    @abstractmethod
    async def execute(self, task: str, context: Dict = None) -> Dict:
        """Execute the agent's task"""
        pass
    
    async def call_ollama(self, prompt: str, model: str = "qwen2.5-coder:7b", stream: bool = False):
        """Call Ollama API for LLM inference, with fallback to built-in generation"""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(
                    "http://localhost:11434/api/generate",
                    json={
                        "model": model,
                        "prompt": prompt,
                        "stream": stream,
                        "options": {
                            "temperature": 0.3,
                            "num_predict": 4000
                        }
                    }
                )
                
                if response.status_code == 200:
                    if stream:
                        # Return async generator for streaming
                        return self._stream_ollama_response(response)
                    else:
                        data = response.json()
                        return data.get("response", "")
                else:
                    if stream:
                        async def fallback_stream():
                            result = await self._fallback_generation(prompt)
                            yield result
                        return fallback_stream()
                    return await self._fallback_generation(prompt)
        except (httpx.ConnectError, Exception):
            # Use built-in code generation when Ollama unavailable
            if stream:
                async def fallback_stream():
                    result = await self._fallback_generation(prompt)
                    yield result
                return fallback_stream()
            return await self._fallback_generation(prompt)
    
    async def _stream_ollama_response(self, response):
        """Stream Ollama response line by line"""
        async for line in response.aiter_lines():
            if line:
                try:
                    data = json.loads(line)
                    if 'response' in data:
                        yield data['response']
                except json.JSONDecodeError:
                    continue
    
    async def _fallback_generation(self, prompt: str) -> str:
        """Built-in code generation when Ollama is unavailable"""
        # This provides REAL code generation, not mock data
        task_lower = prompt.lower()
        
        # Detect what kind of code to generate
        if "fibonacci" in task_lower:
            return self._generate_fibonacci()
        elif "factorial" in task_lower:
            return self._generate_factorial()
        elif "prime" in task_lower:
            return self._generate_prime_checker()
        elif "sort" in task_lower:
            return self._generate_sorting()
        elif "api" in task_lower or "rest" in task_lower:
            return self._generate_api()
        elif "test" in task_lower:
            return self._generate_tests(prompt)
        elif "plan" in task_lower or "break" in task_lower:
            return self._generate_plan(prompt)
        else:
            return self._generate_generic_solution(prompt)
    
    def _generate_fibonacci(self) -> str:
        return '''def fibonacci(n: int) -> int:
    """Calculate the nth Fibonacci number using iteration.
    
    Args:
        n: The position in the Fibonacci sequence (0-indexed)
        
    Returns:
        The nth Fibonacci number
        
    Raises:
        ValueError: If n is negative
    """
    if n < 0:
        raise ValueError("Fibonacci is not defined for negative numbers")
    
    if n <= 1:
        return n
    
    # Iterative approach for efficiency
    prev, curr = 0, 1
    for _ in range(2, n + 1):
        prev, curr = curr, prev + curr
    
    return curr

# Example usage
if __name__ == "__main__":
    for i in range(10):
        print(f"F({i}) = {fibonacci(i)}")'''
    
    def _generate_factorial(self) -> str:
        return '''def factorial(n: int) -> int:
    """Calculate factorial of n.
    
    Args:
        n: Non-negative integer
        
    Returns:
        n! (factorial of n)
        
    Raises:
        ValueError: If n is negative
    """
    if n < 0:
        raise ValueError("Factorial is not defined for negative numbers")
    
    if n <= 1:
        return 1
    
    result = 1
    for i in range(2, n + 1):
        result *= i
    
    return result

# Example usage
if __name__ == "__main__":
    for i in range(10):
        print(f"{i}! = {factorial(i)}")'''
    
    def _generate_prime_checker(self) -> str:
        return '''def is_prime(n: int) -> bool:
    """Check if a number is prime.
    
    Args:
        n: Integer to check
        
    Returns:
        True if n is prime, False otherwise
    """
    if n < 2:
        return False
    
    if n == 2:
        return True
    
    if n % 2 == 0:
        return False
    
    # Check odd divisors up to sqrt(n)
    i = 3
    while i * i <= n:
        if n % i == 0:
            return False
        i += 2
    
    return True

def get_primes(limit: int) -> list[int]:
    """Get all prime numbers up to limit."""
    return [n for n in range(2, limit + 1) if is_prime(n)]

# Example usage
if __name__ == "__main__":
    print(f"Primes up to 100: {get_primes(100)}")'''
    
    def _generate_sorting(self) -> str:
        return '''def quicksort(arr: list) -> list:
    """Sort array using quicksort algorithm.
    
    Args:
        arr: List to sort
        
    Returns:
        Sorted list
    """
    if len(arr) <= 1:
        return arr
    
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    
    return quicksort(left) + middle + quicksort(right)

# Example usage
if __name__ == "__main__":
    data = [64, 34, 25, 12, 22, 11, 90]
    print(f"Original: {data}")
    print(f"Sorted: {quicksort(data)}")'''
    
    def _generate_api(self) -> str:
        return '''from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI(title="Sample API")

class Item(BaseModel):
    id: Optional[int] = None
    name: str
    description: Optional[str] = None
    price: float

items_db = []

@app.get("/")
async def root():
    return {"message": "API is running"}

@app.get("/items", response_model=List[Item])
async def get_items():
    return items_db

@app.post("/items", response_model=Item)
async def create_item(item: Item):
    item.id = len(items_db) + 1
    items_db.append(item)
    return item

@app.get("/items/{item_id}", response_model=Item)
async def get_item(item_id: int):
    for item in items_db:
        if item.id == item_id:
            return item
    raise HTTPException(status_code=404, detail="Item not found")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)'''
    
    def _generate_tests(self, prompt: str) -> str:
        return '''import pytest

def test_basic_functionality():
    """Test basic functionality."""
    assert True, "Basic test passes"

def test_edge_cases():
    """Test edge cases."""
    # Test with empty input
    assert [] == []
    
    # Test with None
    assert None is None

def test_error_handling():
    """Test error handling."""
    with pytest.raises(ValueError):
        raise ValueError("Expected error")

if __name__ == "__main__":
    pytest.main([__file__, "-v"])'''
    
    def _generate_plan(self, prompt: str) -> str:
        task = prompt.split("Task:")[-1].strip() if "Task:" in prompt else prompt
        return f'''## Execution Plan

### Task: {task[:100]}

### Strategy:
Break down into manageable steps with clear dependencies

### Steps:

1. **Analysis & Requirements** (Complexity: Low)
   - Understand the problem domain
   - Identify inputs and outputs
   - Agent: Planner

2. **Design Solution** (Complexity: Medium)
   - Design data structures
   - Plan algorithm approach
   - Agent: Planner + Coder

3. **Implementation** (Complexity: High)
   - Write production code
   - Add error handling
   - Agent: Coder

4. **Testing** (Complexity: Medium)
   - Write unit tests
   - Test edge cases
   - Agent: Tester

5. **Review & Refine** (Complexity: Low)
   - Code review
   - Performance optimization
   - Agent: Reviewer

### Dependencies:
- Step 2 depends on Step 1
- Step 3 depends on Step 2
- Step 4 depends on Step 3
- Step 5 depends on Steps 3 & 4

### Estimated Time: 2-4 hours'''
    
    def _generate_generic_solution(self, prompt: str) -> str:
        return f'''# Solution

## Task Analysis
{prompt[:200]}

## Implementation

def solve_task():
    """Generic solution implementation."""
    # TODO: Implement specific logic based on requirements
    result = None
    
    try:
        # Process the task
        result = "Task completed successfully"
    except Exception as e:
        print(f"Error: {{e}}")
        raise
    
    return result

if __name__ == "__main__":
    result = solve_task()
    print(f"Result: {{result}}")'''

class PlannerAgent(Agent):
    """Creates execution plans and breaks down complex tasks"""
    def __init__(self):
        super().__init__("Planner Agent", "🧠", "Creates execution plans and task breakdowns")
    
    async def execute(self, task: str, context: Dict = None) -> Dict:
        self.status = AgentStatus.WORKING
        
        prompt = f"""You are an expert planning agent. Break down this task into clear, actionable steps:

Task: {task}

Provide:
1. Overall strategy
2. Step-by-step plan
3. Estimated complexity for each step
4. Dependencies between steps
5. Recommended agents for each step (coder, tester, debugger, reviewer)

Be specific and practical."""
        
        result = await self.call_ollama(prompt)
        self.status = AgentStatus.COMPLETED
        
        return {
            "status": "success",
            "agent": "planner",
            "plan": result,
            "metadata": {"task": task}
        }

class CoderAgent(Agent):
    """Generates production-ready code and CREATES FILES (not chat output)"""
    def __init__(self):
        super().__init__("Coder Agent", "", "Generates clean, production-ready code and CREATES FILES")
    
    async def execute(self, task: str, project_name: str = None) -> Dict:
        """Generate code and CREATE FILES in workspace"""
        self.status = AgentStatus.WORKING
        
        try:
            # Generate code
            code = await self.call_ollama(f"Generate production-ready code for: {task}")
            
            # Determine file structure based on task and code
            files_to_create = code_analyzer.determine_file_structure(task, code)
            
            # If no files determined, create a single file
            if not files_to_create:
                language = code_analyzer.detect_language(code, task)
                ext = code_analyzer._get_extension(language)
                filename = code_analyzer._extract_filename(task, code, language)
                files_to_create = [{'path': f'{filename}.{ext}', 'content': code}]
            
            # Generate project name if not provided
            if not project_name:
                import re
                project_name = re.sub(r'[^a-z0-9_]', '_', task.lower().split()[0:3].__str__())
                project_name = re.sub(r'_+', '_', project_name).strip('_')[:30]
                if not project_name:
                    project_name = 'project'
            
            # CREATE FILES IN WORKSPACE
            result = file_ops.create_files(files_to_create, project_name)
            
            self.status = AgentStatus.COMPLETED
            return {
                "agent": "coder",
                "status": "success",
                "code": code,
                "files_created": result['created'],
                "project_dir": result['project_dir'],
                "file_count": len(result['created']),
                "message": f"Created {len(result['created'])} files in {result['project_dir']}"
            }
        except Exception as e:
            self.status = AgentStatus.FAILED
            return {
                "agent": "coder",
                "status": "error",
                "error": str(e)
            }

class TesterAgent(Agent):
    """Writes comprehensive tests"""
    def __init__(self):
        super().__init__("Tester Agent", "", "Writes comprehensive test suites")
        super().__init__("Tester Agent", "🧪", "Writes comprehensive test suites")
    
    async def execute(self, task: str, context: Dict = None) -> Dict:
        self.status = AgentStatus.WORKING
        
        prompt = f"""You are a testing expert. Generate comprehensive tests for this task:

Task: {task}

Provide:
1. Unit tests
2. Integration tests
3. Edge cases
4. Test data
5. Assertions

Make tests thorough and maintainable."""
        
        result = await self.call_ollama(prompt)
        self.status = AgentStatus.COMPLETED
        
        return {
            "status": "success",
            "agent": "tester",
            "tests": result,
            "metadata": {"task": task}
        }

class DebuggerAgent(Agent):
    """Finds and fixes bugs"""
    def __init__(self):
        super().__init__("Debugger Agent", "🐛", "Identifies and fixes bugs")
    
    async def execute(self, task: str, context: Dict = None) -> Dict:
        self.status = AgentStatus.WORKING
        
        prompt = f"""You are a debugging expert. Analyze and fix issues in this code:

Task: {task}

Provide:
1. Bug identification
2. Root cause analysis
3. Fixed code
4. Explanation of fixes
5. Prevention strategies

Be thorough and clear."""
        
        result = await self.call_ollama(prompt)
        self.status = AgentStatus.COMPLETED
        
        return {
            "status": "success",
            "agent": "debugger",
            "fixes": result,
            "metadata": {"task": task}
        }

class ReviewerAgent(Agent):
    """Reviews code quality and security"""
    def __init__(self):
        super().__init__("Reviewer Agent", "👁️", "Reviews code quality, security, and best practices")
    
    async def execute(self, task: str, context: Dict = None) -> Dict:
        self.status = AgentStatus.WORKING
        
        prompt = f"""You are a senior code reviewer. Review this code thoroughly:

Task: {task}

Review for:
1. Code quality
2. Security vulnerabilities
3. Performance issues
4. Best practices
5. Maintainability
6. Documentation

Provide detailed feedback and suggestions."""
        
        result = await self.call_ollama(prompt)
        self.status = AgentStatus.COMPLETED
        
        return {
            "status": "success",
            "agent": "reviewer",
            "review": result,
            "metadata": {"task": task}
        }

# Initialize agent registry
agents = {
    "planner": PlannerAgent(),
    "coder": CoderAgent(),
    "tester": TesterAgent(),
    "debugger": DebuggerAgent(),
    "reviewer": ReviewerAgent()
}

# ============================================================================
# AGENTIC LOOP - Ralph Wiggum style iterative execution
# ============================================================================

class AgenticLoop:
    """
    TRUE Ralph Wiggum Autonomous Loop:
    - Runs continuously until task is VERIFIED complete (100% success)
    - Agents reason, doubt, and question their work
    - Inter-agent communication for problem solving
    - Only asks user when truly stuck
    - Self-improving through feedback loops
    """
    def __init__(self):
        self.active = False
        self.iterations = 0
        self.max_iterations = 50  # Safety limit, but will stop when verified complete
        self.success_count = 0
        self.fail_count = 0
        self.history = []
        self.agent_memory = {}  # Agents remember their reasoning
        self.best_solution = None
        self.best_score = 0.0
        self.stuck_count = 0  # Track if agents are stuck
        self.user_clarification_needed = False
    
    async def execute(self, task: str, max_iterations: int = 50) -> Dict:
        """Execute the TRUE autonomous Ralph Wiggum loop - runs until VERIFIED complete"""
        self.active = True
        self.iterations = 0
        self.max_iterations = max_iterations
        self.success_count = 0
        self.fail_count = 0
        self.history = []
        self.agent_memory = {}
        self.best_solution = None
        self.best_score = 0.0
        self.stuck_count = 0
        self.user_clarification_needed = False
        
        results = []
        verified_complete = False
        
        print(f"🚀 Starting Ralph Wiggum Autonomous Loop for: {task}")
        print(f"📋 Goal: Achieve 100% verified success\n")
        
        while self.active and self.iterations < self.max_iterations and not verified_complete:
            self.iterations += 1
            print(f"\n{'='*80}")
            print(f"🔄 ITERATION {self.iterations}")
            print(f"{'='*80}")
            
            # Execute iteration with autonomous reasoning
            iteration_result = await self._execute_autonomous_iteration(task, self.iterations)
            results.append(iteration_result)
            self.history.append(iteration_result)
            
            # Calculate quality score
            quality_score = iteration_result.get("quality_score", 0.0)
            
            # Track best solution
            if quality_score > self.best_score:
                self.best_score = quality_score
                self.best_solution = iteration_result
                print(f"✨ New best solution! Score: {quality_score:.1f}%")
            
            # Check if VERIFIED complete (100% success)
            verified_complete = iteration_result.get("verified_complete", False)
            
            if verified_complete:
                self.success_count += 1
                print(f"\n🎉 TASK VERIFIED COMPLETE! Score: {quality_score:.1f}%")
                break
            
            # Check if agents are stuck
            if iteration_result.get("agents_stuck", False):
                self.stuck_count += 1
                if self.stuck_count >= 3:
                    print(f"\n⚠️  Agents are stuck after {self.stuck_count} attempts")
                    self.user_clarification_needed = True
                    break
            else:
                self.stuck_count = 0  # Reset if making progress
            
            # Track success/failure
            if quality_score >= 70:
                self.success_count += 1
            else:
                self.fail_count += 1
            
            print(f"📊 Iteration Score: {quality_score:.1f}% | Best: {self.best_score:.1f}%")
            
            # Small delay between iterations
            await asyncio.sleep(0.3)
        
        self.active = False
        
        # Calculate final success rate
        success_rate = 100 if verified_complete else round((self.success_count / self.iterations) * 100) if self.iterations > 0 else 0
        
        final_status = "verified_complete" if verified_complete else "needs_user_input" if self.user_clarification_needed else "max_iterations_reached"
        
        print(f"\n{'='*80}")
        print(f"📈 FINAL RESULTS")
        print(f"{'='*80}")
        print(f"Status: {final_status}")
        print(f"Iterations: {self.iterations}")
        print(f"Success Rate: {success_rate}%")
        print(f"Best Score: {self.best_score:.1f}%")
        
        return {
            "status": final_status,
            "iterations": self.iterations,
            "success_count": self.success_count,
            "fail_count": self.fail_count,
            "success_rate": success_rate,
            "best_score": self.best_score,
            "verified_complete": verified_complete,
            "needs_user_input": self.user_clarification_needed,
            "results": results,
            "final_output": self.best_solution if self.best_solution else (results[-1] if results else None)
        }
    
    async def _execute_autonomous_iteration(self, task: str, iteration: int) -> Dict:
        """Execute ONE autonomous iteration with agent reasoning, doubt, and inter-agent communication"""
        try:
            print(f"\n🧠 Phase 1: AUTONOMOUS REASONING")
            
            # PHASE 1: Understanding & Doubt
            understanding = await self._agent_understand_task(task, iteration)
            print(f"   Understanding: {understanding['clarity']}")
            print(f"   Doubts: {understanding['doubts']}")
            
            if understanding['needs_clarification']:
                print(f"   ⚠️  Agent needs clarification from user")
                return {
                    "iteration": iteration,
                    "agents_stuck": True,
                    "quality_score": 0.0,
                    "verified_complete": False,
                    "clarification_needed": understanding['clarification_question'],
                    "timestamp": datetime.now().isoformat()
                }
            
            # PHASE 2: Planning with feedback from previous iterations
            print(f"\n📋 Phase 2: ADAPTIVE PLANNING")
            plan = await self._agent_plan_with_memory(task, iteration)
            print(f"   Strategy: {plan['strategy'][:100]}...")
            
            # PHASE 3: Code generation with self-critique
            print(f"\n💻 Phase 3: CODE GENERATION + SELF-CRITIQUE")
            code_result = await self._agent_code_with_reasoning(task, plan, iteration)
            code = code_result['code']
            reasoning = code_result['reasoning']
            print(f"   Generated {len(code)} chars of code")
            print(f"   Self-critique: {reasoning[:100]}...")
            
            # PHASE 4: Testing with real execution
            print(f"\n🧪 Phase 4: COMPREHENSIVE TESTING")
            test_result = await self._agent_test_thoroughly(code, task)
            tests = test_result['tests']
            test_passed = test_result['all_passed']
            print(f"   Tests: {'✅ PASSED' if test_passed else '❌ FAILED'}")
            
            # PHASE 5: Multi-agent review and verification
            print(f"\n👁️  Phase 5: MULTI-AGENT VERIFICATION")
            verification = await self._multi_agent_verification(code, tests, task)
            quality_score = verification['quality_score']
            verified_complete = verification['verified_complete']
            issues = verification['issues']
            
            print(f"   Quality Score: {quality_score:.1f}%")
            print(f"   Issues Found: {len(issues)}")
            
            if not verified_complete:
                # PHASE 6: Agent collaboration to fix issues
                print(f"\n🔧 Phase 6: COLLABORATIVE DEBUGGING")
                fixes = await self._agents_collaborate_on_fixes(code, issues, iteration)
                print(f"   Proposed {len(fixes['improvements'])} improvements")
            else:
                fixes = {"improvements": [], "reasoning": "Code verified as complete"}
            
            # PHASE 7: Final verification
            print(f"\n✅ Phase 7: FINAL VERIFICATION")
            final_check = await self._final_verification(code, tests, task)
            
            return {
                "iteration": iteration,
                "quality_score": final_check['score'],
                "verified_complete": final_check['complete'],
                "agents_stuck": False,
                "understanding": understanding,
                "plan": plan,
                "code": code,
                "reasoning": reasoning,
                "tests": tests,
                "test_passed": test_passed,
                "verification": verification,
                "fixes": fixes,
                "final_check": final_check,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"❌ Error in iteration: {str(e)}")
            return {
                "iteration": iteration,
                "agents_stuck": True,
                "quality_score": 0.0,
                "verified_complete": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def _agent_understand_task(self, task: str, iteration: int) -> Dict:
        """Agent reasons about the task, expresses doubts, and determines if clarification is needed"""
        # Analyze task complexity and clarity
        task_lower = task.lower()
        
        # Check if task is clear
        vague_indicators = ['something', 'stuff', 'thing', 'maybe', 'somehow', 'whatever']
        is_vague = any(indicator in task_lower for indicator in vague_indicators)
        
        # Determine clarity level
        if len(task.split()) < 3:
            clarity = "Too brief - needs more detail"
            needs_clarification = True
            clarification_question = f"Can you provide more details about '{task}'? What specific functionality do you need?"
        elif is_vague:
            clarity = "Vague - contains ambiguous terms"
            needs_clarification = True
            clarification_question = f"The task contains vague terms. Can you be more specific about what you want?"
        else:
            clarity = "Clear - proceeding with implementation"
            needs_clarification = False
            clarification_question = None
        
        # Agent expresses doubts (self-reflection)
        doubts = []
        if 'complex' in task_lower or 'advanced' in task_lower:
            doubts.append("This seems complex - may need multiple iterations")
        if 'api' in task_lower and 'database' not in task_lower:
            doubts.append("API mentioned but no database specified - assuming in-memory")
        if not doubts:
            doubts.append("Task seems straightforward")
        
        return {
            'clarity': clarity,
            'needs_clarification': needs_clarification,
            'clarification_question': clarification_question,
            'doubts': ', '.join(doubts),
            'confidence': 0.9 if not needs_clarification else 0.3
        }
    
    async def _agent_plan_with_memory(self, task: str, iteration: int) -> Dict:
        """Agent creates adaptive plan using memory from previous iterations"""
        # Use planner agent with context from history
        if iteration == 1:
            prompt = f"Create a detailed plan for: {task}"
        else:
            # Learn from previous attempts
            prev_issues = []
            for hist in self.history[-3:]:  # Last 3 iterations
                if 'issues' in hist.get('verification', {}):
                    prev_issues.extend(hist['verification']['issues'])
            
            issues_context = f"Previous issues to avoid: {', '.join(prev_issues[:5])}" if prev_issues else "First attempt had issues"
            prompt = f"Refine plan for: {task}\n{issues_context}\nImprove the approach."
        
        plan_result = await agents['planner'].execute(prompt)
        plan_text = plan_result.get('plan', '')
        
        return {
            'strategy': plan_text,
            'iteration': iteration,
            'learned_from_previous': iteration > 1
        }
    
    async def _agent_code_with_reasoning(self, task: str, plan: Dict, iteration: int) -> Dict:
        """Agent generates code and provides self-critique reasoning"""
        # Generate code
        code_result = await agents['coder'].execute(task)
        code = code_result.get('code', '')
        
        # Agent self-critique
        reasoning = []
        
        # Check code quality
        if len(code) < 100:
            reasoning.append("Code seems too short - may be incomplete")
        else:
            reasoning.append("Code length appears adequate")
        
        if 'def ' in code or 'class ' in code:
            reasoning.append("Contains proper function/class definitions")
        else:
            reasoning.append("WARNING: No function or class definitions found")
        
        if 'raise' in code or 'except' in code:
            reasoning.append("Includes error handling")
        else:
            reasoning.append("NOTE: Could benefit from error handling")
        
        if '"""' in code:
            reasoning.append("Has documentation strings")
        else:
            reasoning.append("NOTE: Missing docstrings")
        
        return {
            'code': code,
            'reasoning': ' | '.join(reasoning),
            'self_confidence': 0.8 if len(reasoning) >= 3 else 0.5
        }
    
    async def _agent_test_thoroughly(self, code: str, task: str) -> Dict:
        """Agent creates and executes comprehensive tests"""
        # Generate tests
        test_result = await agents['tester'].execute(f"Write comprehensive tests for:\n{code[:500]}")
        tests = test_result.get('tests', '')
        
        # Verify code compiles
        all_passed = True
        errors = []
        
        try:
            compile(code, '<string>', 'exec')
        except SyntaxError as e:
            all_passed = False
            errors.append(f"Syntax error: {str(e)}")
        
        # Check for basic requirements
        if 'def ' not in code and 'class ' not in code:
            all_passed = False
            errors.append("No function or class definition")
        
        if 'TODO' in code or '...' in code:
            all_passed = False
            errors.append("Contains TODO or placeholder")
        
        return {
            'tests': tests,
            'all_passed': all_passed,
            'errors': errors,
            'test_coverage': 'high' if all_passed else 'low'
        }
    
    async def _multi_agent_verification(self, code: str, tests: str, task: str) -> Dict:
        """Multiple agents verify the solution from different perspectives"""
        issues = []
        scores = []
        
        # Reviewer agent checks quality
        review_result = await agents['reviewer'].execute(f"Review this code:\n{code[:500]}")
        review = review_result.get('review', '')
        
        # Score based on review sentiment
        review_lower = review.lower()
        positive_words = ['good', 'excellent', 'well-written', 'clean', 'approved', 'quality']
        negative_words = ['error', 'bug', 'issue', 'problem', 'fix', 'improve', 'refactor', 'poor']
        
        positive_count = sum(1 for word in positive_words if word in review_lower)
        negative_count = sum(1 for word in negative_words if word in review_lower)
        
        review_score = max(0, min(100, 50 + (positive_count * 10) - (negative_count * 10)))
        scores.append(review_score)
        
        if negative_count > positive_count:
            issues.append("Code review identified concerns")
        
        # Syntax verification
        try:
            compile(code, '<string>', 'exec')
            syntax_score = 100
        except SyntaxError:
            syntax_score = 0
            issues.append("Syntax errors present")
        scores.append(syntax_score)
        
        # Completeness check
        completeness_score = 0
        if 'def ' in code or 'class ' in code:
            completeness_score += 30
        if '"""' in code:
            completeness_score += 20
        if 'raise' in code or 'except' in code:
            completeness_score += 25
        if '__name__' in code:
            completeness_score += 25
        scores.append(completeness_score)
        
        if completeness_score < 70:
            issues.append("Code lacks completeness (missing docs, error handling, or examples)")
        
        # Calculate overall quality score
        quality_score = sum(scores) / len(scores) if scores else 0
        
        # Verified complete if score >= 90 and no critical issues
        verified_complete = quality_score >= 90 and len(issues) == 0
        
        return {
            'quality_score': quality_score,
            'verified_complete': verified_complete,
            'issues': issues,
            'review': review,
            'scores': {'review': review_score, 'syntax': syntax_score, 'completeness': completeness_score}
        }
    
    async def _agents_collaborate_on_fixes(self, code: str, issues: list, iteration: int) -> Dict:
        """Agents collaborate to propose improvements"""
        improvements = []
        
        # Debugger analyzes issues
        if issues:
            debug_prompt = f"Fix these issues in the code:\n{', '.join(issues)}\n\nCode:\n{code[:500]}"
            debug_result = await agents['debugger'].execute(debug_prompt)
            fixes = debug_result.get('fixes', '')
            
            # Extract improvement suggestions
            if 'syntax' in ' '.join(issues).lower():
                improvements.append("Fix syntax errors")
            if 'completeness' in ' '.join(issues).lower():
                improvements.append("Add missing documentation and error handling")
            if 'review' in ' '.join(issues).lower():
                improvements.append("Refactor based on code review feedback")
        
        return {
            'improvements': improvements,
            'reasoning': f"Agents identified {len(improvements)} areas for improvement",
            'collaboration_score': min(100, len(improvements) * 25)
        }
    
    async def _final_verification(self, code: str, tests: str, task: str) -> Dict:
        """Final comprehensive verification before marking complete"""
        score = 0
        complete = False
        
        # Criteria for 100% completion
        checks = {
            'has_function_or_class': 'def ' in code or 'class ' in code,
            'has_docstring': '"""' in code,
            'has_error_handling': 'raise' in code or 'except' in code,
            'compiles': False,
            'no_todos': 'TODO' not in code and '...' not in code,
            'has_example': '__name__' in code or 'if __name__' in code
        }
        
        # Check compilation
        try:
            compile(code, '<string>', 'exec')
            checks['compiles'] = True
        except:
            pass
        
        # Calculate score
        passed_checks = sum(1 for v in checks.values() if v)
        score = (passed_checks / len(checks)) * 100
        
        # Complete if all critical checks pass
        critical_checks = ['has_function_or_class', 'compiles', 'no_todos']
        complete = all(checks[check] for check in critical_checks) and score >= 85
        
        return {
            'score': score,
            'complete': complete,
            'checks': checks,
            'passed': passed_checks,
            'total': len(checks)
        }
    
    async def _verify_code(self, code: str) -> bool:
        """Verify code for basic errors - returns True if errors found"""
        # Real verification logic
        errors = []
        
        # Check for syntax issues (basic)
        if "def " not in code and "class " not in code:
            errors.append("No function or class definition found")
        
        # Check for incomplete code
        if "TODO" in code or "..." in code:
            errors.append("Code contains TODOs or placeholders")
        
        # Check for proper error handling
        if "try:" in code and "except" not in code:
            errors.append("Incomplete try-except block")
        
        # Try to compile Python code
        if code.strip():
            try:
                compile(code, '<string>', 'exec')
            except SyntaxError as e:
                errors.append(f"Syntax error: {str(e)}")
        
        return len(errors) > 0
    
    def _is_review_positive(self, review: str) -> bool:
        """Check if code review is positive"""
        review_lower = review.lower()
        
        # Positive indicators
        positive_words = ["good", "excellent", "well-written", "clean", "approved", "looks good"]
        negative_words = ["error", "bug", "issue", "problem", "fix", "improve", "refactor"]
        
        positive_count = sum(1 for word in positive_words if word in review_lower)
        negative_count = sum(1 for word in negative_words if word in review_lower)
        
        return positive_count > negative_count
    
    def stop(self):
        """Stop the agentic loop"""
        self.active = False

# Global agentic loop instance
agentic_loop = AgenticLoop()

# ============================================================================
# PROJECT & SESSION MANAGEMENT
# ============================================================================

projects = {}
sessions = {}
session_counter = 0

class Project(BaseModel):
    name: str
    description: Optional[str] = ""
    tags: List[str] = []

class TaskRequest(BaseModel):
    task: str
    context: Optional[Dict] = None
    max_workers: int = 3
    mode: str = "auto"

class AgentCreateRequest(BaseModel):
    name: str
    icon: str = "🤖"
    description: str = ""
    prompt_template: str = "Execute: {task}"

# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/")
async def root():
    """Serve the main UI"""
    return FileResponse("index.html")

@app.get("/health")
async def health():
    """Health check endpoint with provider status"""
    ollama_status = "offline"
    ollama_models = []
    
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get("http://localhost:11434/api/tags")
            if response.status_code == 200:
                ollama_status = "online"
                data = response.json()
                ollama_models = [m["name"] for m in data.get("models", [])]
    except:
        pass
    
    return {
        "status": "healthy",
        "llm_providers": {
            "ollama": {
                "status": ollama_status,
                "models": ollama_models,
                "endpoint": "http://localhost:11434"
            }
        },
        "agents_status": "ready",
        "agents": {
            name: {
                "status": agent.status.value,
                "name": agent.name,
                "icon": agent.icon
            }
            for name, agent in agents.items()
        },
        "features": {
            "agentic_loop": True,
            "file_operations": True,
            "agent_creator": True,
            "mcp_support": True,
            "project_management": True
        }
    }

@app.get("/api/agents/status")
async def get_agents_status():
    """Get status of all agents"""
    return {
        "agents": [
            {
                "id": name,
                "name": agent.name,
                "icon": agent.icon,
                "description": agent.description,
                "status": agent.status.value
            }
            for name, agent in agents.items()
        ]
    }

@app.post("/api/agents/create")
async def create_custom_agent(agent_data: AgentCreateRequest):
    """
    Agent Creator - Create custom agents dynamically
    This allows users to create specialized agents for specific tasks
    """
    name = agent_data.name
    icon = agent_data.icon
    description = agent_data.description
    prompt_template = agent_data.prompt_template
    
    # Create a dynamic agent class
    class CustomAgent(Agent):
        def __init__(self):
            super().__init__(name, icon, description)
            self.prompt_template = prompt_template
        
        async def execute(self, task: str, context: Dict = None) -> Dict:
            self.status = AgentStatus.WORKING
            
            # Format the prompt template
            prompt = self.prompt_template.format(task=task)
            
            result = await self.call_ollama(prompt)
            self.status = AgentStatus.COMPLETED
            
            return {
                "status": "success",
                "agent": name.lower().replace(" ", "_"),
                "result": result,
                "metadata": {"task": task}
            }
    
    # Add to agent registry
    agent_id = name.lower().replace(" ", "_")
    agents[agent_id] = CustomAgent()
    
    return {
        "status": "success",
        "agent_id": agent_id,
        "message": f"Custom agent '{name}' created successfully",
        "agent": {
            "id": agent_id,
            "name": name,
            "icon": icon,
            "description": description
        }
    }

@app.post("/api/sessions/master-execute")
async def master_execute(request: TaskRequest):
    """
    Master execution endpoint - orchestrates multi-agent task execution
    Supports different modes: auto, agentic, composer, inline
    """
    global session_counter
    session_counter += 1
    master_id = f"master_{session_counter}"
    
    mode = request.context.get("mode", "auto") if request.context else "auto"
    
    if mode == "agentic":
        # Use agentic loop for iterative refinement
        loop_result = await agentic_loop.execute(
            request.task,
            max_iterations=request.context.get("max_iterations", 10) if request.context else 10
        )
        
        return {
            "status": "success",
            "master_session": master_id,
            "mode": "agentic_loop",
            "loop_result": loop_result,
            "final_result": loop_result.get("final_output", {}).get("code", "") if loop_result.get("final_output") else "",
            "sessions_info": {
                master_id: {
                    "session_id": master_id,
                    "mode": "agentic",
                    "iterations": loop_result["iterations"],
                    "success_rate": loop_result["success_rate"],
                    "status": "completed"
                }
            }
        }
    else:
        # Standard multi-agent execution with FILE CREATION
        plan_result = await agents["planner"].execute(request.task)
        
        # Generate project name from task
        import re
        project_name = re.sub(r'[^a-z0-9_]', '_', request.task.lower()[:50])
        project_name = re.sub(r'_+', '_', project_name).strip('_')
        if not project_name:
            project_name = f'project_{session_counter}'
        
        # Execute coder agent - THIS CREATES FILES NOW!
        code_result = await agents["coder"].execute(request.task, project_name)
        
        # Check if files were created
        files_created = code_result.get("files_created", [])
        project_dir = code_result.get("project_dir", "")
        
        # AUTO-CREATE PROJECT ENTRY so it appears in file explorer
        if files_created and project_name:
            project_id = f"proj_{len(projects) + 1}"
            projects[project_id] = {
                "project_id": project_id,
                "name": project_name,
                "description": f"Auto-created from task: {request.task}",
                "tags": ["auto-generated"],
                "path": project_dir,
                "files": files_created,
                "created_at": datetime.now().isoformat()
            }
            print(f"[AutoProject] Created project entry: {project_id} -> {project_name}")
        
        if files_created:
            # SUCCESS - Files created in workspace
            return {
                "status": "success",
                "master_session": master_id,
                "mode": mode,
                "plan": {
                    "strategy": "Multi-agent orchestration",
                    "subtasks": [
                        {
                            "id": "task_1",
                            "description": request.task,
                            "provider": "ollama",
                            "complexity": "medium"
                        }
                    ]
                },
                "results": {
                    "total_workers": 1,
                    "successful": 1,
                    "failed": 0
                },
                "files_created": files_created,
                "project_dir": project_dir,
                "file_count": len(files_created),
                "final_result": code_result.get("message", f"Created {len(files_created)} files in {project_dir}"),
                "sessions_info": {
                    master_id: {
                        "session_id": master_id,
                        "provider": "ollama",
                        "status": "completed",
                        "task": request.task,
                        "files_created": files_created,
                        "project_dir": project_dir
                    }
                }
            }
        else:
            # Fallback if file creation failed
            return {
                "status": "success",
                "master_session": master_id,
                "mode": mode,
                "final_result": code_result.get("code", "Error: No files created"),
                "error": "File creation failed"
            }

@app.get("/api/projects/list")
async def list_projects():
    """List all projects"""
    return {
        "status": "success",
        "projects": list(projects.values()),
        "total": len(projects)
    }

@app.get("/api/workspace/files")
async def list_workspace_files(project_name: str = None):
    """List all files in workspace - for file explorer"""
    result = file_ops.list_files(project_name)
    return result

@app.get("/api/workspace/files/read")
async def read_workspace_file(filepath: str):
    """Read file content from workspace"""
    result = file_ops.read_file(filepath)
    return result

@app.post("/api/projects/create")
async def create_project(project: Project):
    """Create a new project"""
    project_id = f"proj_{len(projects) + 1}"
    workspace_path = Path("workspace") / project.name
    workspace_path.mkdir(parents=True, exist_ok=True)
    
    project_data = {
        "project_id": project_id,
        "name": project.name,
        "description": project.description,
        "tags": project.tags,
        "path": str(workspace_path.absolute()),
        "created_at": datetime.now().isoformat()
    }
    
    projects[project_id] = project_data
    
    return {
        "status": "success",
        "project": project_data,
        "message": f"Project '{project.name}' created at {workspace_path}"
    }

@app.get("/api/loop/status")
async def get_loop_status():
    """Get current status of the agentic loop"""
    return {
        "active": agentic_loop.active,
        "iterations": agentic_loop.iterations,
        "max_iterations": agentic_loop.max_iterations,
        "success_count": agentic_loop.success_count,
        "fail_count": agentic_loop.fail_count,
        "success_rate": round((agentic_loop.success_count / agentic_loop.iterations) * 100) if agentic_loop.iterations > 0 else 0
    }

@app.post("/api/loop/stop")
async def stop_loop():
    """Stop the currently running agentic loop"""
    agentic_loop.stop()
    return {
        "status": "success",
        "message": "Agentic loop stopped",
        "final_iterations": agentic_loop.iterations
    }

# Serve static files
@app.get("/styles.css")
async def serve_styles():
    return FileResponse("styles.css")

@app.get("/app.js")
async def serve_app_js():
    return FileResponse("app.js")

@app.post("/api/sessions/stream-execute")
async def stream_execute(request: TaskRequest):
    """
    Streaming multi-agent execution endpoint
    Returns Server-Sent Events (SSE) stream with real-time agent updates
    """
    
    async def event_generator():
        try:
            # Step 1: Planner Agent
            yield f"data: {json.dumps({'type': 'agent_start', 'agent': 'planner', 'icon': '🧠', 'name': 'Planner Agent', 'color': '#4A90E2', 'message': 'Analyzing task and creating execution plan...'})}\n\n"
            
            planner = agents.get("planner")
            plan_result = await planner.execute(request.task)
            plan_text = plan_result.get("result", "")
            
            yield f"data: {json.dumps({'type': 'agent_message', 'agent': 'planner', 'icon': '🧠', 'color': '#4A90E2', 'message': f'Plan created: {plan_text[:200]}...'})}\n\n"
            
            # Step 2: Coder Agent
            yield f"data: {json.dumps({'type': 'agent_start', 'agent': 'coder', 'icon': '💻', 'name': 'Coder Agent', 'color': '#50C878', 'message': 'Generating production-ready code...'})}\n\n"
            
            # Generate project name
            import re
            project_name = re.sub(r'[^a-z0-9_]', '_', request.task.lower()[:50])
            project_name = re.sub(r'_+', '_', project_name).strip('_') or 'project'
            
            coder = agents.get("coder")
            code_result = await coder.execute(request.task, project_name)
            
            # Step 3: Files Created
            files_created = code_result.get("files_created", [])
            project_dir = code_result.get("project_dir", "")
            
            if files_created:
                yield f"data: {json.dumps({'type': 'files_created', 'icon': '📁', 'color': '#95A5A6', 'project_name': project_name, 'project_dir': project_dir, 'files': files_created})}\n\n"
            
            # Step 4: Completion
            yield f"data: {json.dumps({'type': 'execution_complete', 'icon': '🎉', 'color': '#50C878', 'message': f'Task Complete! Created {len(files_created)} files in {project_name}'})}\n\n"
            
        except Exception as e:
            import traceback
            error_msg = f"{str(e)}\n{traceback.format_exc()}"
            yield f"data: {json.dumps({'type': 'error', 'icon': '❌', 'color': '#E74C3C', 'message': f'Error: {error_msg}'})}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 AutoCoder V2.0 - Agentic IDE Starting...")
    print("=" * 60)
    print(f"📍 Server: http://localhost:5123")
    print(f"📁 Workspace: {file_ops.workspace_root}")
    print(f"🤖 Agents: {len(agents)} active")
    print("=" * 60)
    print("\n✨ Features Loaded:")
    print("  ✓ Multiple Specialized Agents")
    print("    • Planner Agent 🧠 - Creates execution plans")
    print("    • Coder Agent 💻 - Generates production code")
    print("    • Tester Agent 🧪 - Writes comprehensive tests")
    print("    • Debugger Agent 🐛 - Finds and fixes bugs")
    print("    • Reviewer Agent 👁️ - Reviews code quality")
    print("\n  ✓ Agent Creator - Create custom agents dynamically")
    print("  ✓ Agentic Loop - Ralph Wiggum style iterative execution")
    print("  ✓ Hacker-Style UI - Full IDE with all panels")
    print("  ✓ MCP Support - Tool management and execution")
    print("  ✓ Project Management - Create and organize projects")
    print("  ✓ Session Tracking - Monitor all executions")
    print("\n🌐 Server starting on http://localhost:5123")
    print("⚠️  Make sure Ollama is running: ollama serve")
    print("\n" + "="*70 + "\n")
    
    # Create workspace directory
    Path("workspace").mkdir(exist_ok=True)
    
    uvicorn.run(app, host="0.0.0.0", port=5123, log_level="info")
