"""
Plan Storage - Manages plan persistence (JSON + Markdown).
Handles saving/loading plans to both database and file system.
"""

import json
import os
from pathlib import Path
from typing import Dict, Optional

from app.storage.models import Plan, Project


class PlanStorage:
    """
    Manages plan storage in both database and file system.

    Plans are stored in two formats:
    1. JSON: Structured data for processing (data/projects/{project_id}/plan.json)
    2. Markdown: Human-readable format (data/projects/{project_id}/plan.md)
    """

    def __init__(self, data_dir: str = "data"):
        """
        Initialize plan storage.

        Args:
            data_dir: Base directory for data storage
        """
        self.data_dir = Path(data_dir)
        os.makedirs(self.data_dir, exist_ok=True)

    def get_project_dir(self, project_id: str) -> Path:
        """
        Get project directory path.

        Args:
            project_id: Project ID

        Returns:
            Path to project directory
        """
        project_dir = self.data_dir / "projects" / project_id
        os.makedirs(project_dir, exist_ok=True)
        return project_dir

    def save_plan_json(self, project_id: str, plan_data: Dict) -> str:
        """
        Save plan as JSON file.

        Args:
            project_id: Project ID
            plan_data: Plan data dictionary

        Returns:
            Path to saved JSON file
        """
        project_dir = self.get_project_dir(project_id)
        json_path = project_dir / "plan.json"

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(plan_data, f, indent=2)

        print(f"💾 Saved plan JSON: {json_path}")
        return str(json_path)

    def save_plan_markdown(self, project_id: str, markdown_content: str) -> str:
        """
        Save plan as Markdown file.

        Args:
            project_id: Project ID
            markdown_content: Plan in Markdown format

        Returns:
            Path to saved Markdown file
        """
        project_dir = self.get_project_dir(project_id)
        md_path = project_dir / "plan.md"

        with open(md_path, "w", encoding="utf-8") as f:
            f.write(markdown_content)

        print(f"📄 Saved plan Markdown: {md_path}")
        return str(md_path)

    def load_plan_json(self, project_id: str) -> Optional[Dict]:
        """
        Load plan from JSON file.

        Args:
            project_id: Project ID

        Returns:
            Plan data dictionary or None if not found
        """
        project_dir = self.get_project_dir(project_id)
        json_path = project_dir / "plan.json"

        if not json_path.exists():
            return None

        with open(json_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_plan_markdown(self, project_id: str) -> Optional[str]:
        """
        Load plan from Markdown file.

        Args:
            project_id: Project ID

        Returns:
            Markdown content or None if not found
        """
        project_dir = self.get_project_dir(project_id)
        md_path = project_dir / "plan.md"

        if not md_path.exists():
            return None

        with open(md_path, "r", encoding="utf-8") as f:
            return f.read()

    async def save_plan(
        self,
        plan: Plan,
        project: Project,
        plan_json: Dict,
        plan_markdown: str,
    ) -> Plan:
        """
        Save complete plan (DB + files).

        Args:
            plan: Plan model instance
            project: Project model instance
            plan_json: Plan JSON data
            plan_markdown: Plan Markdown content

        Returns:
            Updated Plan instance
        """
        # Save to file system
        json_path = self.save_plan_json(project.id, plan_json)
        md_path = self.save_plan_markdown(project.id, plan_markdown)

        # Update plan with file paths and structure
        plan.json_file_path = json_path
        plan.markdown_file_path = md_path
        plan.structure = plan_json

        return plan

    async def load_plan(self, plan: Plan) -> Dict:
        """
        Load complete plan data.

        Args:
            plan: Plan model instance

        Returns:
            Dictionary with plan_json and plan_markdown
        """
        plan_json = None
        plan_markdown = None

        # Try to load from file paths
        if plan.json_file_path:
            try:
                with open(plan.json_file_path, "r", encoding="utf-8") as f:
                    plan_json = json.load(f)
            except Exception as e:
                print(f"⚠️  Error loading plan JSON: {e}")

        if plan.markdown_file_path:
            try:
                with open(plan.markdown_file_path, "r", encoding="utf-8") as f:
                    plan_markdown = f.read()
            except Exception as e:
                print(f"⚠️  Error loading plan Markdown: {e}")

        # Fallback to database structure
        if plan_json is None and plan.structure:
            plan_json = plan.structure

        return {
            "plan_json": plan_json or {},
            "plan_markdown": plan_markdown or "",
        }

    def create_logs_dir(self, project_id: str) -> Path:
        """
        Create logs directory for project.

        Args:
            project_id: Project ID

        Returns:
            Path to logs directory
        """
        logs_dir = self.get_project_dir(project_id) / "logs"
        os.makedirs(logs_dir, exist_ok=True)
        return logs_dir

    def create_checkpoints_dir(self, project_id: str) -> Path:
        """
        Create checkpoints directory for project.

        Args:
            project_id: Project ID

        Returns:
            Path to checkpoints directory
        """
        checkpoints_dir = self.get_project_dir(project_id) / "checkpoints"
        os.makedirs(checkpoints_dir, exist_ok=True)
        return checkpoints_dir

    def get_workspace_path(self, project_id: str) -> Path:
        """
        Get workspace path for code generation.

        Args:
            project_id: Project ID

        Returns:
            Path to workspace directory
        """
        workspace_path = self.get_project_dir(project_id) / "workspace"
        os.makedirs(workspace_path, exist_ok=True)
        return workspace_path
