#!/usr/bin/env python3
"""
Enhanced File Manager - Devin-style project workspace management
Handles file operations with proper isolation and verification
"""

import os
import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
import hashlib
import logging

logger = logging.getLogger(__name__)


class FileStatus(str, Enum):
    CREATED = "created"
    MODIFIED = "modified"
    VERIFIED = "verified"
    FAILED = "failed"
    PENDING = "pending"


@dataclass
class FileMetadata:
    path: str
    relative_path: str
    size: int
    created_at: str
    modified_at: str
    status: FileStatus
    checksum: str
    language: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class ProjectWorkspace:
    project_id: str
    project_name: str
    workspace_path: str
    files: Dict[str, FileMetadata]
    created_at: str
    language: str
    has_tests: bool = False
    has_ui: bool = False
    is_verified: bool = False
    
    def to_dict(self) -> Dict:
        data = asdict(self)
        data['files'] = {k: v.to_dict() if isinstance(v, FileMetadata) else v 
                        for k, v in self.files.items()}
        return data


class EnhancedFileManager:
    """Manages project workspaces with isolation and verification"""
    
    def __init__(self, workspace_root: str = "workspace"):
        self.workspace_root = Path(workspace_root).absolute()
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        
        self.metadata_dir = self.workspace_root / ".metadata"
        self.metadata_dir.mkdir(exist_ok=True)
        
        self.projects: Dict[str, ProjectWorkspace] = {}
        self._load_projects()
        
        logger.info(f"Enhanced File Manager initialized at: {self.workspace_root}")
    
    def _load_projects(self):
        """Load existing projects from metadata"""
        for meta_file in self.metadata_dir.glob("*.json"):
            try:
                with open(meta_file, 'r') as f:
                    data = json.load(f)
                    
                    # Reconstruct FileMetadata objects
                    files = {}
                    for path, file_data in data.get('files', {}).items():
                        files[path] = FileMetadata(**file_data)
                    
                    data['files'] = files
                    project = ProjectWorkspace(**data)
                    self.projects[project.project_id] = project
                    
            except Exception as e:
                logger.error(f"Failed to load project metadata {meta_file}: {e}")
    
    def _save_project_metadata(self, project: ProjectWorkspace):
        """Save project metadata to disk"""
        meta_file = self.metadata_dir / f"{project.project_id}.json"
        try:
            with open(meta_file, 'w') as f:
                json.dump(project.to_dict(), f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save project metadata: {e}")
    
    def create_project_workspace(
        self, 
        project_id: str, 
        project_name: str,
        language: str = "python"
    ) -> ProjectWorkspace:
        """Create isolated workspace for a project"""
        
        # Sanitize project name for filesystem
        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in project_name)
        workspace_path = self.workspace_root / safe_name
        
        # Create workspace directory
        workspace_path.mkdir(parents=True, exist_ok=True)
        
        # Create project structure based on language
        self._create_project_structure(workspace_path, language)
        
        # Create project workspace object
        project = ProjectWorkspace(
            project_id=project_id,
            project_name=project_name,
            workspace_path=str(workspace_path),
            files={},
            created_at=datetime.now().isoformat(),
            language=language
        )
        
        self.projects[project_id] = project
        self._save_project_metadata(project)
        
        logger.info(f"Created workspace for {project_name} at {workspace_path}")
        return project
    
    def _create_project_structure(self, workspace_path: Path, language: str):
        """Create standard project structure"""
        
        structures = {
            "python": {
                "dirs": ["src", "tests", "docs"],
                "files": {
                    "README.md": "# Project\n\nAutomatically generated project.",
                    "requirements.txt": "",
                    ".gitignore": "__pycache__/\n*.pyc\n.pytest_cache/\nvenv/\n"
                }
            },
            "node": {
                "dirs": ["src", "tests", "public"],
                "files": {
                    "README.md": "# Project\n\nAutomatically generated project.",
                    "package.json": json.dumps({
                        "name": workspace_path.name,
                        "version": "1.0.0",
                        "scripts": {"test": "jest", "start": "node src/index.js"}
                    }, indent=2),
                    ".gitignore": "node_modules/\ndist/\n.env\n"
                }
            }
        }
        
        structure = structures.get(language, structures["python"])
        
        # Create directories
        for dir_name in structure["dirs"]:
            (workspace_path / dir_name).mkdir(exist_ok=True)
        
        # Create files
        for file_name, content in structure["files"].items():
            file_path = workspace_path / file_name
            if not file_path.exists():
                file_path.write_text(content)
    
    def create_file(
        self, 
        project_id: str, 
        relative_path: str, 
        content: str,
        verify: bool = True
    ) -> Dict[str, Any]:
        """Create a file in project workspace with verification"""
        
        project = self.projects.get(project_id)
        if not project:
            return {"success": False, "error": f"Project {project_id} not found"}
        
        workspace_path = Path(project.workspace_path)
        file_path = workspace_path / relative_path
        
        try:
            # Create parent directories
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write file
            file_path.write_text(content, encoding='utf-8')
            
            # Calculate checksum
            checksum = hashlib.md5(content.encode()).hexdigest()
            
            # Detect language
            language = self._detect_language(relative_path)
            
            # Create metadata
            metadata = FileMetadata(
                path=str(file_path),
                relative_path=relative_path,
                size=len(content),
                created_at=datetime.now().isoformat(),
                modified_at=datetime.now().isoformat(),
                status=FileStatus.CREATED,
                checksum=checksum,
                language=language
            )
            
            # Verify file was created
            if verify:
                if file_path.exists() and file_path.stat().st_size > 0:
                    metadata.status = FileStatus.VERIFIED
                    logger.info(f"✓ File verified: {relative_path}")
                else:
                    metadata.status = FileStatus.FAILED
                    logger.error(f"✗ File verification failed: {relative_path}")
                    return {"success": False, "error": "File verification failed"}
            
            # Update project
            project.files[relative_path] = metadata
            
            # Check for special files
            if "test" in relative_path.lower():
                project.has_tests = True
            if any(ui in relative_path.lower() for ui in ["app.py", "index.html", "main.js"]):
                project.has_ui = True
            
            self._save_project_metadata(project)
            
            return {
                "success": True,
                "file_path": str(file_path),
                "relative_path": relative_path,
                "size": len(content),
                "status": metadata.status.value,
                "checksum": checksum
            }
            
        except Exception as e:
            logger.error(f"Failed to create file {relative_path}: {e}")
            return {"success": False, "error": str(e)}
    
    def create_multiple_files(
        self, 
        project_id: str, 
        files: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """Create multiple files and verify all succeeded"""
        
        results = {
            "success": True,
            "created": [],
            "failed": [],
            "total": len(files),
            "verified_count": 0
        }
        
        for file_info in files:
            path = file_info.get('path') or file_info.get('filename')
            content = file_info.get('content', '')
            
            result = self.create_file(project_id, path, content)
            
            if result["success"]:
                results["created"].append(result)
                if result.get("status") == FileStatus.VERIFIED.value:
                    results["verified_count"] += 1
            else:
                results["failed"].append({
                    "path": path,
                    "error": result.get("error")
                })
                results["success"] = False
        
        # Update project verification status
        project = self.projects.get(project_id)
        if project and results["success"] and results["verified_count"] == results["total"]:
            project.is_verified = True
            self._save_project_metadata(project)
        
        return results
    
    def read_file(self, project_id: str, relative_path: str) -> Optional[str]:
        """Read file content from project workspace"""
        
        project = self.projects.get(project_id)
        if not project:
            return None
        
        file_path = Path(project.workspace_path) / relative_path
        
        try:
            if file_path.exists():
                return file_path.read_text(encoding='utf-8')
        except Exception as e:
            logger.error(f"Failed to read file {relative_path}: {e}")
        
        return None
    
    def list_project_files(self, project_id: str) -> List[Dict[str, Any]]:
        """List all files in project workspace"""
        
        project = self.projects.get(project_id)
        if not project:
            return []
        
        workspace_path = Path(project.workspace_path)
        files = []
        
        for file_path in workspace_path.rglob("*"):
            if file_path.is_file() and not str(file_path).startswith(str(self.metadata_dir)):
                relative = file_path.relative_to(workspace_path)
                files.append({
                    "path": str(relative),
                    "size": file_path.stat().st_size,
                    "modified": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
                })
        
        return files
    
    def get_project_info(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed project information"""
        
        project = self.projects.get(project_id)
        if not project:
            return None
        
        return {
            "project_id": project.project_id,
            "project_name": project.project_name,
            "workspace_path": project.workspace_path,
            "language": project.language,
            "file_count": len(project.files),
            "has_tests": project.has_tests,
            "has_ui": project.has_ui,
            "is_verified": project.is_verified,
            "created_at": project.created_at,
            "files": [f.to_dict() for f in project.files.values()]
        }
    
    def verify_project_integrity(self, project_id: str) -> Dict[str, Any]:
        """Verify all files in project exist and are valid"""
        
        project = self.projects.get(project_id)
        if not project:
            return {"success": False, "error": "Project not found"}
        
        verification = {
            "success": True,
            "total_files": len(project.files),
            "verified": 0,
            "missing": [],
            "corrupted": []
        }
        
        for relative_path, metadata in project.files.items():
            file_path = Path(metadata.path)
            
            if not file_path.exists():
                verification["missing"].append(relative_path)
                verification["success"] = False
                continue
            
            # Verify checksum
            content = file_path.read_text(encoding='utf-8')
            checksum = hashlib.md5(content.encode()).hexdigest()
            
            if checksum != metadata.checksum:
                verification["corrupted"].append(relative_path)
                verification["success"] = False
            else:
                verification["verified"] += 1
        
        project.is_verified = verification["success"]
        self._save_project_metadata(project)
        
        return verification
    
    def delete_project(self, project_id: str) -> bool:
        """Delete project workspace and metadata"""
        
        project = self.projects.get(project_id)
        if not project:
            return False
        
        try:
            # Delete workspace
            workspace_path = Path(project.workspace_path)
            if workspace_path.exists():
                shutil.rmtree(workspace_path)
            
            # Delete metadata
            meta_file = self.metadata_dir / f"{project_id}.json"
            if meta_file.exists():
                meta_file.unlink()
            
            # Remove from memory
            del self.projects[project_id]
            
            logger.info(f"Deleted project: {project_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete project: {e}")
            return False
    
    def _detect_language(self, filename: str) -> Optional[str]:
        """Detect programming language from file extension"""
        
        extensions = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.jsx': 'react',
            '.tsx': 'react',
            '.go': 'go',
            '.rs': 'rust',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.html': 'html',
            '.css': 'css',
            '.json': 'json',
            '.md': 'markdown'
        }
        
        ext = Path(filename).suffix.lower()
        return extensions.get(ext)
    
    def get_all_projects(self) -> List[Dict[str, Any]]:
        """Get all projects summary"""
        
        return [
            {
                "project_id": p.project_id,
                "project_name": p.project_name,
                "language": p.language,
                "file_count": len(p.files),
                "has_tests": p.has_tests,
                "has_ui": p.has_ui,
                "is_verified": p.is_verified,
                "created_at": p.created_at
            }
            for p in self.projects.values()
        ]
