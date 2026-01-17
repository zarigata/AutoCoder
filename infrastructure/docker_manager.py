#!/usr/bin/env python3
"""
Docker Manager - Devin-style isolated execution environment
Manages Docker containers for each project with UI preview support
"""

import docker
import asyncio
import json
from pathlib import Path
from typing import Dict, Optional, List, Any
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ContainerStatus(str, Enum):
    CREATING = "creating"
    RUNNING = "running"
    STOPPED = "stopped"
    ERROR = "error"
    BUILDING = "building"


@dataclass
class ContainerInfo:
    container_id: str
    project_id: str
    status: ContainerStatus
    ports: Dict[str, int]
    workspace_path: str
    preview_url: Optional[str] = None
    logs: List[str] = None
    
    def __post_init__(self):
        if self.logs is None:
            self.logs = []


class DockerManager:
    """Manages Docker containers for isolated project execution"""
    
    def __init__(self, workspace_root: str = "workspace"):
        self.workspace_root = Path(workspace_root).absolute()
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        
        try:
            self.client = docker.from_env()
            logger.info("Docker client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Docker client: {e}")
            self.client = None
        
        self.containers: Dict[str, ContainerInfo] = {}
        self.base_port = 8000
        self.next_port = self.base_port
    
    def is_available(self) -> bool:
        """Check if Docker is available"""
        return self.client is not None
    
    async def create_project_container(
        self, 
        project_id: str, 
        project_name: str,
        language: str = "python",
        expose_ui: bool = False
    ) -> ContainerInfo:
        """Create an isolated Docker container for a project"""
        
        if not self.is_available():
            raise RuntimeError("Docker is not available")
        
        project_path = self.workspace_root / project_name
        project_path.mkdir(parents=True, exist_ok=True)
        
        # Determine base image based on language
        base_images = {
            "python": "python:3.11-slim",
            "node": "node:18-alpine",
            "go": "golang:1.21-alpine",
            "rust": "rust:1.75-alpine",
            "java": "openjdk:17-slim",
        }
        base_image = base_images.get(language.lower(), "python:3.11-slim")
        
        # Create Dockerfile
        dockerfile_content = self._generate_dockerfile(language, expose_ui)
        dockerfile_path = project_path / "Dockerfile"
        dockerfile_path.write_text(dockerfile_content)
        
        # Allocate ports
        ports = {}
        if expose_ui:
            ui_port = self._allocate_port()
            ports["3000/tcp"] = ui_port
            ports["8080/tcp"] = self._allocate_port()
        
        # Build and run container
        try:
            container_info = ContainerInfo(
                container_id="",
                project_id=project_id,
                status=ContainerStatus.BUILDING,
                ports=ports,
                workspace_path=str(project_path),
                preview_url=f"http://localhost:{ports.get('3000/tcp', '')}" if expose_ui else None
            )
            
            self.containers[project_id] = container_info
            
            # Build image
            logger.info(f"Building Docker image for {project_name}...")
            image, build_logs = self.client.images.build(
                path=str(project_path),
                tag=f"autocoder-{project_name}:latest",
                rm=True
            )
            
            for log in build_logs:
                if 'stream' in log:
                    container_info.logs.append(log['stream'].strip())
            
            # Run container
            logger.info(f"Starting container for {project_name}...")
            container = self.client.containers.run(
                image.id,
                detach=True,
                volumes={str(project_path): {'bind': '/workspace', 'mode': 'rw'}},
                ports=ports,
                name=f"autocoder-{project_name}",
                working_dir="/workspace",
                command="tail -f /dev/null",  # Keep container running
                remove=False
            )
            
            container_info.container_id = container.id
            container_info.status = ContainerStatus.RUNNING
            
            logger.info(f"Container created: {container.id[:12]}")
            return container_info
            
        except Exception as e:
            logger.error(f"Failed to create container: {e}")
            container_info.status = ContainerStatus.ERROR
            container_info.logs.append(f"Error: {str(e)}")
            raise
    
    def _generate_dockerfile(self, language: str, expose_ui: bool) -> str:
        """Generate Dockerfile based on project requirements"""
        
        dockerfiles = {
            "python": """FROM python:3.11-slim

WORKDIR /workspace

# Install common dependencies
RUN apt-get update && apt-get install -y \\
    git curl vim nano \\
    && rm -rf /var/lib/apt/lists/*

# Install Python packages
RUN pip install --no-cache-dir \\
    pytest pytest-cov \\
    black flake8 mypy \\
    fastapi uvicorn \\
    requests httpx

{ui_setup}

CMD ["tail", "-f", "/dev/null"]
""",
            "node": """FROM node:18-alpine

WORKDIR /workspace

# Install common tools
RUN apk add --no-cache git curl vim nano

# Install global packages
RUN npm install -g \\
    typescript \\
    @types/node \\
    jest \\
    eslint \\
    prettier

{ui_setup}

CMD ["tail", "-f", "/dev/null"]
""",
        }
        
        ui_setup = """
# Expose ports for UI preview
EXPOSE 3000 8080

# Install UI development tools
RUN pip install --no-cache-dir streamlit gradio flask
""" if language == "python" and expose_ui else ""
        
        ui_setup_node = """
# Expose ports for UI preview
EXPOSE 3000 8080

# Install UI frameworks
RUN npm install -g vite create-react-app
""" if language == "node" and expose_ui else ""
        
        template = dockerfiles.get(language, dockerfiles["python"])
        return template.format(ui_setup=ui_setup if language == "python" else ui_setup_node)
    
    def _allocate_port(self) -> int:
        """Allocate next available port"""
        port = self.next_port
        self.next_port += 1
        return port
    
    async def execute_in_container(
        self, 
        project_id: str, 
        command: str,
        timeout: int = 30
    ) -> Dict[str, Any]:
        """Execute command in project container"""
        
        container_info = self.containers.get(project_id)
        if not container_info:
            raise ValueError(f"No container found for project {project_id}")
        
        try:
            container = self.client.containers.get(container_info.container_id)
            
            # Execute command
            exec_result = container.exec_run(
                cmd=f"sh -c '{command}'",
                workdir="/workspace",
                demux=True
            )
            
            stdout = exec_result.output[0].decode() if exec_result.output[0] else ""
            stderr = exec_result.output[1].decode() if exec_result.output[1] else ""
            
            return {
                "exit_code": exec_result.exit_code,
                "stdout": stdout,
                "stderr": stderr,
                "success": exec_result.exit_code == 0
            }
            
        except Exception as e:
            logger.error(f"Failed to execute command: {e}")
            return {
                "exit_code": -1,
                "stdout": "",
                "stderr": str(e),
                "success": False
            }
    
    async def run_tests_in_container(self, project_id: str) -> Dict[str, Any]:
        """Run tests in container and return results"""
        
        container_info = self.containers.get(project_id)
        if not container_info:
            raise ValueError(f"No container found for project {project_id}")
        
        # Detect test framework and run tests
        test_commands = [
            "python -m pytest -v --tb=short",
            "npm test",
            "go test ./...",
            "cargo test"
        ]
        
        for cmd in test_commands:
            result = await self.execute_in_container(project_id, cmd)
            if result["success"] or "pytest" in result["stdout"] or "test" in result["stdout"].lower():
                return result
        
        return {"success": False, "error": "No test framework detected"}
    
    async def start_ui_preview(self, project_id: str, command: str = None) -> str:
        """Start UI preview server in container"""
        
        container_info = self.containers.get(project_id)
        if not container_info or not container_info.preview_url:
            raise ValueError("UI preview not available for this project")
        
        # Auto-detect and start appropriate server
        if not command:
            # Try to detect what to run
            commands = [
                "python -m streamlit run app.py --server.port 3000",
                "python app.py",
                "npm start",
                "npm run dev"
            ]
            command = commands[0]  # Default to streamlit
        
        # Execute in background
        container = self.client.containers.get(container_info.container_id)
        container.exec_run(
            cmd=f"sh -c '{command} &'",
            workdir="/workspace",
            detach=True
        )
        
        return container_info.preview_url
    
    async def stop_container(self, project_id: str) -> bool:
        """Stop and remove project container"""
        
        container_info = self.containers.get(project_id)
        if not container_info:
            return False
        
        try:
            container = self.client.containers.get(container_info.container_id)
            container.stop(timeout=5)
            container.remove()
            
            container_info.status = ContainerStatus.STOPPED
            logger.info(f"Container stopped: {project_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop container: {e}")
            return False
    
    async def get_container_logs(self, project_id: str, tail: int = 100) -> List[str]:
        """Get container logs"""
        
        container_info = self.containers.get(project_id)
        if not container_info:
            return []
        
        try:
            container = self.client.containers.get(container_info.container_id)
            logs = container.logs(tail=tail).decode().split('\n')
            return logs
        except Exception as e:
            logger.error(f"Failed to get logs: {e}")
            return [f"Error: {str(e)}"]
    
    def get_all_containers(self) -> Dict[str, ContainerInfo]:
        """Get all managed containers"""
        return self.containers
    
    async def cleanup_all(self):
        """Stop and remove all managed containers"""
        for project_id in list(self.containers.keys()):
            await self.stop_container(project_id)
