"""
File Manager Agent - Handles file operations within project folders.
"""

from typing import Dict, Optional, Any, List
from pathlib import Path
import structlog

from autocoder.agents.base import Agent, AgentResult, AgentStatus
from autocoder.llm.orchestrator import LLMOrchestrator, TaskComplexity
from autocoder.core.project_manager import ProjectManager

logger = structlog.get_logger()


class FileManagerAgent(Agent):
    """Agent responsible for managing files within projects."""
    
    def __init__(self, llm_orchestrator: LLMOrchestrator, project_manager: ProjectManager):
        super().__init__(
            name="FileManager",
            description="managing files and directories within projects",
            llm_orchestrator=llm_orchestrator,
            complexity=TaskComplexity.SIMPLE
        )
        self.project_manager = project_manager
    
    def get_system_prompt(self) -> str:
        return """You are a File Manager Agent responsible for organizing and managing files within projects.

Your responsibilities:
1. Create files in the correct project folder
2. Organize files with proper structure
3. Ensure files don't mix between projects
4. Track file locations and metadata

Guidelines:
- Always create files within the project's designated folder
- Use appropriate file extensions
- Create necessary subdirectories
- Maintain clean project structure
"""
    
    async def execute(self, task: str, context: Optional[Dict[str, Any]] = None) -> AgentResult:
        """Execute file management task."""
        self.set_status(AgentStatus.RUNNING)
        
        try:
            if not context or 'project_id' not in context:
                return AgentResult(
                    status=AgentStatus.FAILED,
                    output=None,
                    error="No project_id provided in context"
                )
            
            project_id = context['project_id']
            project_path = self.project_manager.get_project_path(project_id)
            
            if not project_path:
                return AgentResult(
                    status=AgentStatus.FAILED,
                    output=None,
                    error=f"Project {project_id} not found"
                )
            
            action = context.get('action', 'create')
            
            if action == 'create':
                result = await self._create_file(project_id, project_path, context)
            elif action == 'read':
                result = await self._read_file(project_path, context)
            elif action == 'update':
                result = await self._update_file(project_id, project_path, context)
            elif action == 'delete':
                result = await self._delete_file(project_path, context)
            elif action == 'list':
                result = await self._list_files(project_path)
            else:
                return AgentResult(
                    status=AgentStatus.FAILED,
                    output=None,
                    error=f"Unknown action: {action}"
                )
            
            self.set_status(AgentStatus.SUCCESS)
            return result
            
        except Exception as e:
            logger.error(f"File manager error: {e}")
            self.set_status(AgentStatus.FAILED)
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error=str(e)
            )
    
    async def _create_file(
        self, 
        project_id: str, 
        project_path: Path, 
        context: Dict[str, Any]
    ) -> AgentResult:
        """Create a new file in the project."""
        filename = context.get('filename')
        content = context.get('content', '')
        subdir = context.get('subdir', '')
        
        if not filename:
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error="No filename provided"
            )
        
        if subdir:
            file_path = project_path / subdir / filename
            file_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            file_path = project_path / filename
        
        file_path.write_text(content)
        
        self.project_manager.add_file_to_project(project_id, str(file_path))
        
        logger.info(f"Created file: {file_path}")
        
        return AgentResult(
            status=AgentStatus.SUCCESS,
            output={
                "action": "created",
                "file_path": str(file_path),
                "filename": filename,
                "size": len(content)
            },
            metadata={"project_id": project_id}
        )
    
    async def _read_file(self, project_path: Path, context: Dict[str, Any]) -> AgentResult:
        """Read a file from the project."""
        filename = context.get('filename')
        
        if not filename:
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error="No filename provided"
            )
        
        file_path = project_path / filename
        
        if not file_path.exists():
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error=f"File not found: {filename}"
            )
        
        content = file_path.read_text()
        
        return AgentResult(
            status=AgentStatus.SUCCESS,
            output={
                "action": "read",
                "filename": filename,
                "content": content,
                "size": len(content)
            }
        )
    
    async def _update_file(
        self, 
        project_id: str, 
        project_path: Path, 
        context: Dict[str, Any]
    ) -> AgentResult:
        """Update an existing file."""
        filename = context.get('filename')
        content = context.get('content', '')
        
        if not filename:
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error="No filename provided"
            )
        
        file_path = project_path / filename
        
        if not file_path.exists():
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error=f"File not found: {filename}"
            )
        
        file_path.write_text(content)
        
        logger.info(f"Updated file: {file_path}")
        
        return AgentResult(
            status=AgentStatus.SUCCESS,
            output={
                "action": "updated",
                "filename": filename,
                "size": len(content)
            }
        )
    
    async def _delete_file(self, project_path: Path, context: Dict[str, Any]) -> AgentResult:
        """Delete a file from the project."""
        filename = context.get('filename')
        
        if not filename:
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error="No filename provided"
            )
        
        file_path = project_path / filename
        
        if not file_path.exists():
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error=f"File not found: {filename}"
            )
        
        file_path.unlink()
        
        logger.info(f"Deleted file: {file_path}")
        
        return AgentResult(
            status=AgentStatus.SUCCESS,
            output={
                "action": "deleted",
                "filename": filename
            }
        )
    
    async def _list_files(self, project_path: Path) -> AgentResult:
        """List all files in the project."""
        files = []
        
        for file_path in project_path.rglob('*'):
            if file_path.is_file():
                relative_path = file_path.relative_to(project_path)
                files.append({
                    "path": str(relative_path),
                    "size": file_path.stat().st_size,
                    "modified": file_path.stat().st_mtime
                })
        
        return AgentResult(
            status=AgentStatus.SUCCESS,
            output={
                "action": "list",
                "files": files,
                "count": len(files)
            }
        )
