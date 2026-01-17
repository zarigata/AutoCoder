"""
Streaming endpoint for multi-agent orchestration with real-time chat updates
"""
import json
import asyncio
from typing import AsyncGenerator

async def stream_multi_agent_execution(task: str, agents_dict: dict, file_ops, code_analyzer, project_name: str = None) -> AsyncGenerator[str, None]:
    """
    Stream multi-agent execution with color-coded agent messages
    
    Agent Colors:
    - Planner (🧠): #4A90E2 (blue)
    - Coder (💻): #50C878 (green)
    - Tester (🧪): #FFB347 (orange)
    - Reviewer (👁️): #9B59B6 (purple)
    - System: #95A5A6 (gray)
    """
    
    try:
        # Step 1: Planner Agent - Analyze and decompose task
        yield json.dumps({
            "type": "agent_start",
            "agent": "planner",
            "icon": "🧠",
            "name": "Planner Agent",
            "color": "#4A90E2",
            "message": "Analyzing task and creating execution plan..."
        }) + "\n"
        
        await asyncio.sleep(0.1)  # Small delay for UI update
        
        planner = agents_dict.get("planner")
        plan_result = await planner.execute(task)
        
        # Parse the plan to extract subtasks
        plan_text = plan_result.get("result", "")
        
        yield json.dumps({
            "type": "agent_message",
            "agent": "planner",
            "icon": "🧠",
            "color": "#4A90E2",
            "message": f"**Execution Plan Created**\n\n{plan_text[:500]}..."
        }) + "\n"
        
        # Detect if this is a web project
        task_lower = task.lower()
        is_web_project = any(keyword in task_lower for keyword in [
            'webpage', 'web page', 'website', 'html', 'css', 'frontend', 
            'web app', 'calculator with graph', 'dashboard', 'ui', 'interface'
        ])
        
        # Step 2: Coder Agent - Generate code
        yield json.dumps({
            "type": "agent_start",
            "agent": "coder",
            "icon": "💻",
            "name": "Coder Agent",
            "color": "#50C878",
            "message": "Generating production-ready code..."
        }) + "\n"
        
        await asyncio.sleep(0.1)
        
        coder = agents_dict.get("coder")
        
        # Enhanced prompt for web projects
        if is_web_project:
            enhanced_task = f"""Create a COMPLETE web application for: {task}

IMPORTANT: Generate ALL necessary files:
1. index.html - Complete HTML structure with proper layout
2. styles.css - Beautiful, modern CSS styling
3. script.js - Full JavaScript functionality
4. Any additional files needed

Make it production-ready with:
- Modern, responsive design
- Clean, well-commented code
- Proper error handling
- Beautiful UI/UX

Generate COMPLETE, WORKING code for each file."""
            
            # Stream code generation
            code_stream = await coder.call_ollama(enhanced_task, stream=True)
            full_code = ""
            
            async for chunk in code_stream:
                full_code += chunk
                # Stream code chunks to frontend
                yield json.dumps({
                    "type": "agent_stream",
                    "agent": "coder",
                    "icon": "💻",
                    "color": "#50C878",
                    "chunk": chunk
                }) + "\n"
            
            # Analyze code to determine file structure
            files_to_create = code_analyzer.determine_file_structure(enhanced_task, full_code)
            
            # If analyzer didn't detect multiple files, manually parse for web project
            if len(files_to_create) <= 1 and is_web_project:
                files_to_create = parse_web_project_files(full_code)
            
        else:
            # Regular code generation
            code_result = await coder.execute(task, project_name)
            full_code = code_result.get("code", "")
            files_to_create = code_result.get("files_created", [])
            
            yield json.dumps({
                "type": "agent_message",
                "agent": "coder",
                "icon": "💻",
                "color": "#50C878",
                "message": f"✅ Code generated successfully\n\n```\n{full_code[:300]}...\n```"
            }) + "\n"
        
        # Step 3: Create files in workspace
        yield json.dumps({
            "type": "system_message",
            "icon": "📁",
            "color": "#95A5A6",
            "message": f"Creating {len(files_to_create)} files in workspace..."
        }) + "\n"
        
        if not project_name:
            import re
            project_name = re.sub(r'[^a-z0-9_]', '_', task.lower()[:50])
            project_name = re.sub(r'_+', '_', project_name).strip('_')
        
        result = file_ops.create_files(files_to_create, project_name)
        
        yield json.dumps({
            "type": "files_created",
            "icon": "✅",
            "color": "#50C878",
            "files": result['created'],
            "project_dir": result['project_dir'],
            "project_name": project_name
        }) + "\n"
        
        # Step 4: Tester Agent - Generate tests (optional, for complex tasks)
        if "test" in task_lower or len(files_to_create) > 2:
            yield json.dumps({
                "type": "agent_start",
                "agent": "tester",
                "icon": "🧪",
                "name": "Tester Agent",
                "color": "#FFB347",
                "message": "Generating test cases..."
            }) + "\n"
            
            await asyncio.sleep(0.1)
            
            tester = agents_dict.get("tester")
            test_result = await tester.execute(task)
            
            yield json.dumps({
                "type": "agent_message",
                "agent": "tester",
                "icon": "🧪",
                "color": "#FFB347",
                "message": f"✅ Test suite created\n\n{test_result.get('result', '')[:200]}..."
            }) + "\n"
        
        # Step 5: Final summary
        yield json.dumps({
            "type": "execution_complete",
            "icon": "🎉",
            "color": "#50C878",
            "message": f"**Task Complete!**\n\n✅ Created {len(result['created'])} files\n📁 Project: {project_name}\n📂 Location: {result['project_dir']}",
            "files_created": result['created'],
            "project_dir": result['project_dir'],
            "project_name": project_name
        }) + "\n"
        
    except Exception as e:
        yield json.dumps({
            "type": "error",
            "icon": "❌",
            "color": "#E74C3C",
            "message": f"Error during execution: {str(e)}"
        }) + "\n"


def parse_web_project_files(code: str) -> list:
    """Parse code output to extract HTML, CSS, and JS files for web projects"""
    files = []
    
    # Try to find file markers in the code
    import re
    
    # Pattern 1: Explicit file markers like "// filename.ext" or "<!-- filename.ext -->"
    file_pattern = r'(?:<!--\s*|//\s*|#\s*)([a-zA-Z0-9_-]+\.(html|css|js|py|json))'
    matches = re.finditer(file_pattern, code, re.IGNORECASE)
    
    if matches:
        # Extract content between file markers
        for match in matches:
            filename = match.group(1)
            # Find content until next file marker or end
            start = match.end()
            next_match = re.search(file_pattern, code[start:], re.IGNORECASE)
            end = start + next_match.start() if next_match else len(code)
            content = code[start:end].strip()
            
            if content:
                files.append({'path': filename, 'content': content})
    
    # Pattern 2: Code blocks with language hints
    if not files:
        # Look for ```html, ```css, ```javascript blocks
        html_match = re.search(r'```html\s*(.*?)```', code, re.DOTALL | re.IGNORECASE)
        css_match = re.search(r'```css\s*(.*?)```', code, re.DOTALL | re.IGNORECASE)
        js_match = re.search(r'```(?:javascript|js)\s*(.*?)```', code, re.DOTALL | re.IGNORECASE)
        
        if html_match:
            files.append({'path': 'index.html', 'content': html_match.group(1).strip()})
        if css_match:
            files.append({'path': 'styles.css', 'content': css_match.group(1).strip()})
        if js_match:
            files.append({'path': 'script.js', 'content': js_match.group(1).strip()})
    
    # Pattern 3: Detect by content if no markers found
    if not files:
        # Check if code contains HTML
        if '<html' in code.lower() or '<!doctype' in code.lower():
            # Try to split by obvious boundaries
            if '<style>' in code and '</style>' in code:
                # Extract inline CSS
                css_content = re.search(r'<style>(.*?)</style>', code, re.DOTALL)
                if css_content:
                    files.append({'path': 'styles.css', 'content': css_content.group(1).strip()})
                    code = code.replace(css_content.group(0), '<link rel="stylesheet" href="styles.css">')
            
            if '<script>' in code and '</script>' in code:
                # Extract inline JS
                js_content = re.search(r'<script>(.*?)</script>', code, re.DOTALL)
                if js_content:
                    files.append({'path': 'script.js', 'content': js_content.group(1).strip()})
                    code = code.replace(js_content.group(0), '<script src="script.js"></script>')
            
            files.append({'path': 'index.html', 'content': code})
    
    # If still no files, create a single file
    if not files:
        files.append({'path': 'main.js', 'content': code})
    
    return files
