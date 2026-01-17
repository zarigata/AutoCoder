#!/usr/bin/env python3
"""
Integration Layer - Connects new infrastructure with existing autocoder.py
Provides backward compatibility and enhanced features
"""

import asyncio
import logging
from typing import Dict, Any, Optional, Callable
from pathlib import Path

logger = logging.getLogger(__name__)


class IntegrationLayer:
    """
    Bridges the gap between old FileOperations and new Enhanced system
    Provides unified interface for both systems
    """
    
    def __init__(self, workspace_root: str = "workspace"):
        self.workspace_root = Path(workspace_root).absolute()
        
        # Try to import new infrastructure
        try:
            from infrastructure.docker_manager import DockerManager
            from infrastructure.enhanced_file_manager import EnhancedFileManager
            from infrastructure.decisive_agent_loop import DecisiveAgentLoop
            
            self.enhanced_file_manager = EnhancedFileManager(workspace_root)
            self.docker_manager = DockerManager(workspace_root)
            self.use_enhanced = True
            
            logger.info("✓ Enhanced infrastructure loaded")
        except ImportError as e:
            logger.warning(f"Enhanced infrastructure not available: {e}")
            self.enhanced_file_manager = None
            self.docker_manager = None
            self.use_enhanced = False
        
        # Active loops
        self.active_loops: Dict[str, Any] = {}
    
    def create_files_enhanced(
        self, 
        files: list, 
        project_name: str = None,
        enable_docker: bool = False,
        language: str = "python"
    ) -> Dict[str, Any]:
        """
        Enhanced file creation with Docker support
        Falls back to basic creation if enhanced not available
        """
        
        if not self.use_enhanced or not self.enhanced_file_manager:
            # Fallback to basic file creation
            return self._create_files_basic(files, project_name)
        
        try:
            # Create or get project workspace
            project_id = self._get_or_create_project(project_name, language)
            
            # Create files using enhanced manager
            result = self.enhanced_file_manager.create_multiple_files(
                project_id=project_id,
                files=files
            )
            
            # Optionally create Docker container
            container_info = None
            if enable_docker and self.docker_manager and self.docker_manager.is_available():
                try:
                    container_info = asyncio.run(
                        self.docker_manager.create_project_container(
                            project_id=project_id,
                            project_name=project_name or "default",
                            language=language,
                            expose_ui=False
                        )
                    )
                except Exception as e:
                    logger.warning(f"Docker container creation failed: {e}")
            
            return {
                'success': result['success'],
                'created': result.get('created', []),
                'failed': result.get('failed', []),
                'verified_count': result.get('verified_count', 0),
                'project_id': project_id,
                'project_dir': self.enhanced_file_manager.projects[project_id].workspace_path,
                'container': {
                    'enabled': container_info is not None,
                    'status': container_info.status.value if container_info else None
                } if enable_docker else None
            }
            
        except Exception as e:
            logger.error(f"Enhanced file creation failed: {e}")
            return self._create_files_basic(files, project_name)
    
    def _create_files_basic(self, files: list, project_name: str = None) -> Dict[str, Any]:
        """Basic file creation without enhanced features"""
        created = []
        errors = []
        
        if project_name:
            project_dir = self.workspace_root / project_name
            project_dir.mkdir(parents=True, exist_ok=True)
        else:
            project_dir = self.workspace_root
        
        for file_info in files:
            try:
                filepath = project_dir / file_info['path']
                filepath.parent.mkdir(parents=True, exist_ok=True)
                filepath.write_text(file_info['content'])
                created.append(str(filepath))
            except Exception as e:
                errors.append(f"Failed to create {file_info['path']}: {str(e)}")
        
        return {
            'success': len(errors) == 0,
            'created': created,
            'errors': errors,
            'project_dir': str(project_dir)
        }
    
    def _get_or_create_project(self, project_name: str, language: str) -> str:
        """Get existing project or create new one"""
        
        # Check if project exists
        for project_id, project in self.enhanced_file_manager.projects.items():
            if project.project_name == project_name:
                return project_id
        
        # Create new project
        import uuid
        project_id = str(uuid.uuid4())
        self.enhanced_file_manager.create_project_workspace(
            project_id=project_id,
            project_name=project_name or f"project_{project_id[:8]}",
            language=language
        )
        
        return project_id
    
    async def start_decisive_loop(
        self,
        project_name: str,
        task_description: str,
        llm_generate_func: Callable,
        language: str = "python",
        max_iterations: int = 50
    ) -> Dict[str, Any]:
        """
        Start decisive agent loop for task execution
        
        Args:
            project_name: Name of project to work on
            task_description: User's task request
            llm_generate_func: Async function to call LLM
            language: Programming language
            max_iterations: Maximum loop iterations
        """
        
        if not self.use_enhanced:
            return {
                'success': False,
                'error': 'Enhanced infrastructure not available'
            }
        
        try:
            from infrastructure.decisive_agent_loop import DecisiveAgentLoop
            
            # Get or create project
            project_id = self._get_or_create_project(project_name, language)
            
            # Create loop instance
            loop = DecisiveAgentLoop(
                file_manager=self.enhanced_file_manager,
                docker_manager=self.docker_manager if self.docker_manager.is_available() else None,
                max_iterations=max_iterations
            )
            
            # Store loop
            import uuid
            loop_id = str(uuid.uuid4())
            self.active_loops[loop_id] = loop
            
            # Start loop execution
            result = await loop.start_loop(
                project_id=project_id,
                user_request=task_description,
                llm_generate_func=llm_generate_func,
                context={'language': language}
            )
            
            # Add project info to result
            result['project_id'] = project_id
            result['loop_id'] = loop_id
            result['project_dir'] = self.enhanced_file_manager.projects[project_id].workspace_path
            
            return result
            
        except Exception as e:
            logger.error(f"Decisive loop failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_loop_status(self, loop_id: str) -> Optional[Dict[str, Any]]:
        """Get status of active loop"""
        loop = self.active_loops.get(loop_id)
        if loop:
            return loop.get_status()
        return None
    
    def stop_loop(self, loop_id: str) -> bool:
        """Stop active loop"""
        if loop_id in self.active_loops:
            del self.active_loops[loop_id]
            return True
        return False
    
    def get_project_info(self, project_name: str) -> Optional[Dict[str, Any]]:
        """Get project information"""
        if not self.use_enhanced:
            return None
        
        for project_id, project in self.enhanced_file_manager.projects.items():
            if project.project_name == project_name:
                return self.enhanced_file_manager.get_project_info(project_id)
        
        return None
    
    def list_all_projects(self) -> list:
        """List all projects"""
        if not self.use_enhanced:
            return []
        
        return self.enhanced_file_manager.get_all_projects()
    
    def verify_project(self, project_name: str) -> Optional[Dict[str, Any]]:
        """Verify project integrity"""
        if not self.use_enhanced:
            return None
        
        for project_id, project in self.enhanced_file_manager.projects.items():
            if project.project_name == project_name:
                return self.enhanced_file_manager.verify_project_integrity(project_id)
        
        return None
    
    def execute_in_docker(
        self,
        project_name: str,
        command: str,
        timeout: int = 30
    ) -> Optional[Dict[str, Any]]:
        """Execute command in Docker container"""
        if not self.use_enhanced or not self.docker_manager:
            return None
        
        for project_id, project in self.enhanced_file_manager.projects.items():
            if project.project_name == project_name:
                return asyncio.run(
                    self.docker_manager.execute_in_container(
                        project_id=project_id,
                        command=command,
                        timeout=timeout
                    )
                )
        
        return None
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status"""
        return {
            'enhanced_mode': self.use_enhanced,
            'docker_available': self.docker_manager.is_available() if self.docker_manager else False,
            'projects_count': len(self.enhanced_file_manager.projects) if self.enhanced_file_manager else 0,
            'active_loops': len(self.active_loops),
            'workspace_root': str(self.workspace_root)
        }


# Global integration instance
_integration_layer = None

def get_integration_layer(workspace_root: str = "workspace") -> IntegrationLayer:
    """Get or create integration layer singleton"""
    global _integration_layer
    if _integration_layer is None:
        _integration_layer = IntegrationLayer(workspace_root)
    return _integration_layer
