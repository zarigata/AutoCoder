"""
File Operations API Endpoints
Add these to autocoder.py to enable file creation, testing, and workspace management
"""

# Add these endpoints after the existing API endpoints in autocoder.py

@app.get("/api/files/list")
async def list_workspace_files(project_name: str = None):
    """List all files in workspace or specific project"""
    result = file_ops.list_files(project_name)
    return result

@app.post("/api/files/create")
async def create_files_endpoint(files: List[Dict[str, str]], project_name: str = None):
    """Create multiple files in workspace"""
    result = file_ops.create_files(files, project_name)
    return result

@app.post("/api/files/edit")
async def edit_file_endpoint(filepath: str, content: str):
    """Edit or create a file"""
    result = file_ops.edit_file(filepath, content)
    return result

@app.get("/api/files/read")
async def read_file_endpoint(filepath: str):
    """Read file content"""
    result = file_ops.read_file(filepath)
    return result

@app.post("/api/code/run")
async def run_code_endpoint(filepath: str, language: str = "python"):
    """Execute code file and return output"""
    result = file_ops.run_code(filepath, language)
    return result

@app.post("/api/code/test")
async def run_tests_endpoint(project_name: str, test_command: str = None):
    """Run tests in project"""
    result = file_ops.run_tests(project_name, test_command)
    return result

@app.get("/api/git/status")
async def git_status_endpoint(project_name: str = None):
    """Get git status"""
    result = file_ops.git_status(project_name)
    return result
