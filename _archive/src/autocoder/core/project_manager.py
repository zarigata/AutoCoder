"""
Project Manager - Handles project folder creation and organization.
Each user project gets its own isolated folder to prevent file mixing.
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
import structlog
from pydantic import BaseModel

logger = structlog.get_logger()


class ProjectMetadata(BaseModel):
    """Metadata for a project."""
    project_id: str
    name: str
    description: Optional[str] = None
    created_at: str
    updated_at: str
    path: str
    files: List[str] = []
    tags: List[str] = []


class ProjectManager:
    """Manages project folders and organization."""
    
    def __init__(self, base_workspace: str = "/workspace"):
        self.base_workspace = Path(base_workspace)
        self.projects_dir = self.base_workspace / "projects"
        self.metadata_file = self.base_workspace / "projects_metadata.json"
        self._ensure_workspace_structure()
        self.projects: Dict[str, ProjectMetadata] = self._load_metadata()
    
    def _ensure_workspace_structure(self) -> None:
        """Ensure workspace directories exist."""
        self.base_workspace.mkdir(parents=True, exist_ok=True)
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        
        if not self.metadata_file.exists():
            self.metadata_file.write_text("{}")
    
    def _load_metadata(self) -> Dict[str, ProjectMetadata]:
        """Load project metadata from disk."""
        try:
            data = json.loads(self.metadata_file.read_text())
            return {
                pid: ProjectMetadata(**meta) 
                for pid, meta in data.items()
            }
        except Exception as e:
            logger.warning(f"Failed to load project metadata: {e}")
            return {}
    
    def _save_metadata(self) -> None:
        """Save project metadata to disk."""
        try:
            data = {
                pid: meta.model_dump() 
                for pid, meta in self.projects.items()
            }
            self.metadata_file.write_text(json.dumps(data, indent=2))
        except Exception as e:
            logger.error(f"Failed to save project metadata: {e}")
    
    def create_project(
        self, 
        name: str, 
        description: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> ProjectMetadata:
        """Create a new project with its own folder."""
        project_id = self._generate_project_id(name)
        project_path = self.projects_dir / project_id
        
        if project_path.exists():
            raise ValueError(f"Project '{name}' already exists")
        
        project_path.mkdir(parents=True, exist_ok=True)
        
        now = datetime.now().isoformat()
        metadata = ProjectMetadata(
            project_id=project_id,
            name=name,
            description=description,
            created_at=now,
            updated_at=now,
            path=str(project_path),
            tags=tags or []
        )
        
        self.projects[project_id] = metadata
        self._save_metadata()
        
        logger.info(f"Created project: {name}", project_id=project_id, path=str(project_path))
        return metadata
    
    def get_project(self, project_id: str) -> Optional[ProjectMetadata]:
        """Get project metadata by ID."""
        return self.projects.get(project_id)
    
    def get_project_by_name(self, name: str) -> Optional[ProjectMetadata]:
        """Get project metadata by name."""
        project_id = self._generate_project_id(name)
        return self.projects.get(project_id)
    
    def list_projects(self) -> List[ProjectMetadata]:
        """List all projects."""
        return list(self.projects.values())
    
    def delete_project(self, project_id: str) -> bool:
        """Delete a project and its folder."""
        if project_id not in self.projects:
            return False
        
        metadata = self.projects[project_id]
        project_path = Path(metadata.path)
        
        if project_path.exists():
            import shutil
            shutil.rmtree(project_path)
        
        del self.projects[project_id]
        self._save_metadata()
        
        logger.info(f"Deleted project: {metadata.name}", project_id=project_id)
        return True
    
    def add_file_to_project(self, project_id: str, file_path: str) -> None:
        """Track a file in a project."""
        if project_id not in self.projects:
            raise ValueError(f"Project {project_id} not found")
        
        metadata = self.projects[project_id]
        if file_path not in metadata.files:
            metadata.files.append(file_path)
            metadata.updated_at = datetime.now().isoformat()
            self._save_metadata()
    
    def get_project_path(self, project_id: str) -> Optional[Path]:
        """Get the filesystem path for a project."""
        metadata = self.projects.get(project_id)
        return Path(metadata.path) if metadata else None
    
    def _generate_project_id(self, name: str) -> str:
        """Generate a project ID from name."""
        import re
        clean_name = re.sub(r'[^a-zA-Z0-9_-]', '_', name.lower())
        clean_name = re.sub(r'_+', '_', clean_name).strip('_')
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{clean_name}_{timestamp}"
    
    def update_project(
        self, 
        project_id: str, 
        name: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Optional[ProjectMetadata]:
        """Update project metadata."""
        if project_id not in self.projects:
            return None
        
        metadata = self.projects[project_id]
        
        if name:
            metadata.name = name
        if description is not None:
            metadata.description = description
        if tags is not None:
            metadata.tags = tags
        
        metadata.updated_at = datetime.now().isoformat()
        self._save_metadata()
        
        return metadata
    
    def search_projects(self, query: str) -> List[ProjectMetadata]:
        """Search projects by name, description, or tags."""
        query_lower = query.lower()
        results = []
        
        for metadata in self.projects.values():
            if (query_lower in metadata.name.lower() or
                (metadata.description and query_lower in metadata.description.lower()) or
                any(query_lower in tag.lower() for tag in metadata.tags)):
                results.append(metadata)
        
        return results
