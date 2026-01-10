"""
Templates module - Multi-language project templates.

Provides project scaffolding for various languages and frameworks.
"""

from app.templates.project_templates import (
    ProjectFramework,
    ProjectLanguage,
    ProjectTemplate,
    ProjectTemplateGenerator,
    get_template_generator,
)

__all__ = [
    "ProjectFramework",
    "ProjectLanguage",
    "ProjectTemplate",
    "ProjectTemplateGenerator",
    "get_template_generator",
]
