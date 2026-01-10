"""
Documentation module - Automatic documentation generation.

Provides tools for generating comprehensive project documentation.
"""

from app.documentation.doc_generator import (
    DocType,
    DocumentationGenerator,
    ProjectInfo,
    get_documentation_generator,
)

__all__ = [
    "DocType",
    "DocumentationGenerator",
    "ProjectInfo",
    "get_documentation_generator",
]
