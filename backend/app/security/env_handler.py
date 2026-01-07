"""
Environment Handler - Manage .env files and environment variables for AutoCoder.

This module handles:
- Loading and parsing .env files
- Detecting missing required variables
- Validating variable formats
- Generating .env.example templates
- Environment variable injection

Author: AutoCoder Development Team
Version: 1.0.0
"""

import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, Any
from dataclasses import dataclass
from enum import Enum

from dotenv import load_dotenv, dotenv_values


class VarStatus(str, Enum):
    """Environment variable status."""
    SET = "set"
    MISSING = "missing"
    INVALID = "invalid"
    OPTIONAL = "optional"


@dataclass
class EnvVar:
    """Environment variable definition."""
    name: str
    description: str
    required: bool = True
    default: Optional[str] = None
    pattern: Optional[str] = None
    example: Optional[str] = None

    def validate(self, value: Optional[str]) -> Tuple[bool, Optional[str]]:
        """
        Validate environment variable value.

        Args:
            value: Variable value to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        if value is None:
            if self.required:
                return False, f"{self.name} is required but not set"
            return True, None

        # Check pattern if provided
        if self.pattern and not re.match(self.pattern, value):
            return False, f"{self.name} does not match required format"

        return True, None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "required": self.required,
            "default": self.default,
            "pattern": self.pattern,
            "example": self.example,
        }


class EnvHandler:
    """
    Environment variable handler with validation and management.

    Manages .env files and environment variables with:
    - Loading from .env files
    - Validation of required variables
    - Format checking
    - Template generation
    """

    # Known environment variables for AutoCoder
    KNOWN_VARS = {
        "ANTHROPIC_API_KEY": EnvVar(
            name="ANTHROPIC_API_KEY",
            description="Claude API key from Anthropic",
            required=False,
            pattern=r"^sk-ant-[a-zA-Z0-9_-]+$",
            example="sk-ant-api03-xxx",
        ),
        "GOOGLE_API_KEY": EnvVar(
            name="GOOGLE_API_KEY",
            description="Google Gemini API key",
            required=False,
            pattern=r"^AIza[a-zA-Z0-9_-]+$",
            example="AIzaXXX",
        ),
        "OPENAI_API_KEY": EnvVar(
            name="OPENAI_API_KEY",
            description="OpenAI API key",
            required=False,
            pattern=r"^sk-[a-zA-Z0-9]+$",
            example="sk-XXX",
        ),
        "GITHUB_TOKEN": EnvVar(
            name="GITHUB_TOKEN",
            description="GitHub personal access token",
            required=False,
            pattern=r"^(ghp|gho|ghu|ghs|ghr)_[a-zA-Z0-9]{36,255}$",
            example="ghp_XXX",
        ),
        "OLLAMA_HOST": EnvVar(
            name="OLLAMA_HOST",
            description="Ollama server host",
            required=False,
            default="http://localhost:11434",
            example="http://localhost:11434",
        ),
        "DATABASE_URL": EnvVar(
            name="DATABASE_URL",
            description="Database connection URL",
            required=False,
            default="sqlite+aiosqlite:///./data/autocoder.db",
            example="sqlite+aiosqlite:///./data/autocoder.db",
        ),
        "API_HOST": EnvVar(
            name="API_HOST",
            description="API server host",
            required=False,
            default="0.0.0.0",
            example="0.0.0.0",
        ),
        "API_PORT": EnvVar(
            name="API_PORT",
            description="API server port",
            required=False,
            default="8000",
            pattern=r"^\d{1,5}$",
            example="8000",
        ),
        "LOG_LEVEL": EnvVar(
            name="LOG_LEVEL",
            description="Logging level",
            required=False,
            default="INFO",
            pattern=r"^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$",
            example="INFO",
        ),
    }

    def __init__(self, env_file: Optional[Path] = None):
        """
        Initialize environment handler.

        Args:
            env_file: Path to .env file (default: .env in current directory)
        """
        self.env_file = env_file or Path(".env")
        self._loaded_vars: Dict[str, str] = {}
        self._load_env()

    def _load_env(self):
        """Load environment variables from .env file."""
        if self.env_file.exists():
            # Load into os.environ
            load_dotenv(self.env_file, override=True)

            # Also parse file for our records
            self._loaded_vars = dotenv_values(self.env_file)
        else:
            self._loaded_vars = {}

    def get(self, name: str, default: Optional[str] = None) -> Optional[str]:
        """
        Get environment variable value.

        Checks in order: os.environ, loaded .env file, default.

        Args:
            name: Variable name
            default: Default value

        Returns:
            Variable value or default
        """
        # Check os.environ first (highest priority)
        value = os.getenv(name)
        if value is not None:
            return value

        # Check loaded .env file
        if name in self._loaded_vars:
            return self._loaded_vars[name]

        # Check known vars for default
        if name in self.KNOWN_VARS:
            known_default = self.KNOWN_VARS[name].default
            if known_default is not None:
                return known_default

        return default

    def set(self, name: str, value: str, persist: bool = True):
        """
        Set environment variable.

        Args:
            name: Variable name
            value: Variable value
            persist: Write to .env file
        """
        # Set in current process
        os.environ[name] = value

        # Update loaded vars
        self._loaded_vars[name] = value

        # Persist to file if requested
        if persist:
            self._persist_to_file(name, value)

    def _persist_to_file(self, name: str, value: str):
        """
        Persist variable to .env file.

        Args:
            name: Variable name
            value: Variable value
        """
        lines = []

        # Read existing lines if file exists
        if self.env_file.exists():
            lines = self.env_file.read_text().splitlines()

        # Find and update or append
        found = False
        for i, line in enumerate(lines):
            if line.strip() and not line.strip().startswith("#"):
                parts = line.split("=", 1)
                if len(parts) == 2 and parts[0].strip() == name:
                    lines[i] = f"{name}={value}"
                    found = True
                    break

        if not found:
            lines.append(f"{name}={value}")

        # Write back
        self.env_file.parent.mkdir(parents=True, exist_ok=True)
        self.env_file.write_text("\n".join(lines) + "\n")

        # Set restrictive permissions
        os.chmod(self.env_file, 0o600)

    def validate(self, names: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Validate environment variables.

        Args:
            names: Variable names to validate (None = validate all known vars)

        Returns:
            Validation results dictionary
        """
        if names is None:
            names = list(self.KNOWN_VARS.keys())

        results = {
            "valid": True,
            "variables": {},
            "errors": [],
            "warnings": [],
        }

        for name in names:
            var_result = {
                "status": VarStatus.SET,
                "value_set": False,
                "valid": True,
                "error": None,
            }

            value = self.get(name)

            if value is None:
                if name in self.KNOWN_VARS:
                    var = self.KNOWN_VARS[name]
                    if var.required:
                        var_result["status"] = VarStatus.MISSING
                        var_result["valid"] = False
                        var_result["error"] = f"{name} is required but not set"
                        results["errors"].append(var_result["error"])
                        results["valid"] = False
                    else:
                        var_result["status"] = VarStatus.OPTIONAL
                else:
                    var_result["status"] = VarStatus.MISSING
                    results["warnings"].append(f"{name} not set")
            else:
                var_result["value_set"] = True

                # Validate format if known var
                if name in self.KNOWN_VARS:
                    is_valid, error = self.KNOWN_VARS[name].validate(value)
                    if not is_valid:
                        var_result["status"] = VarStatus.INVALID
                        var_result["valid"] = False
                        var_result["error"] = error
                        results["errors"].append(error)
                        results["valid"] = False

            results["variables"][name] = var_result

        return results

    def get_missing_required(self) -> List[str]:
        """
        Get list of missing required variables.

        Returns:
            List of variable names that are required but not set
        """
        missing = []

        for name, var in self.KNOWN_VARS.items():
            if var.required and self.get(name) is None:
                missing.append(name)

        return missing

    def generate_example(self, output_path: Optional[Path] = None) -> str:
        """
        Generate .env.example file content.

        Args:
            output_path: Optional path to write example file

        Returns:
            Example file content
        """
        lines = [
            "# AutoCoder Environment Variables",
            "# Copy this file to .env and fill in your values",
            "",
        ]

        # Group by category
        categories = {
            "LLM API Keys": [
                "ANTHROPIC_API_KEY",
                "GOOGLE_API_KEY",
                "OPENAI_API_KEY",
            ],
            "Git Integration": [
                "GITHUB_TOKEN",
            ],
            "Server Configuration": [
                "API_HOST",
                "API_PORT",
                "LOG_LEVEL",
            ],
            "LLM Configuration": [
                "OLLAMA_HOST",
            ],
            "Database": [
                "DATABASE_URL",
            ],
        }

        for category, var_names in categories.items():
            lines.append(f"# {category}")

            for name in var_names:
                if name in self.KNOWN_VARS:
                    var = self.KNOWN_VARS[name]

                    # Add description
                    lines.append(f"# {var.description}")

                    # Add required/optional indicator
                    if var.required:
                        lines.append("# REQUIRED")
                    else:
                        lines.append("# Optional")

                    # Add example value
                    example_value = var.example or var.default or "your_value_here"
                    if var.required:
                        lines.append(f"{name}={example_value}")
                    else:
                        lines.append(f"# {name}={example_value}")

                    lines.append("")

        content = "\n".join(lines)

        # Write to file if path provided
        if output_path:
            output_path.write_text(content)

        return content

    def check_health(self) -> Dict[str, Any]:
        """
        Check environment health.

        Returns:
            Health check results
        """
        validation = self.validate()

        return {
            "env_file_exists": self.env_file.exists(),
            "variables_loaded": len(self._loaded_vars),
            "validation": validation["valid"],
            "missing_required": self.get_missing_required(),
            "errors": validation["errors"],
            "warnings": validation["warnings"],
            "healthy": validation["valid"] and self.env_file.exists(),
        }

    def inject_into_environ(self, prefix: Optional[str] = None):
        """
        Inject all loaded variables into os.environ.

        Args:
            prefix: Optional prefix to add to variable names
        """
        for name, value in self._loaded_vars.items():
            env_name = f"{prefix}{name}" if prefix else name
            os.environ[env_name] = value


def create_env_handler(env_file: Optional[Path] = None) -> EnvHandler:
    """
    Factory function to create EnvHandler instance.

    Args:
        env_file: Path to .env file

    Returns:
        EnvHandler instance
    """
    return EnvHandler(env_file)


# Global instance
_env_handler: Optional[EnvHandler] = None


def get_env_handler(env_file: Optional[Path] = None) -> EnvHandler:
    """
    Get or create global environment handler.

    Args:
        env_file: Path to .env file

    Returns:
        EnvHandler instance
    """
    global _env_handler

    if _env_handler is None:
        _env_handler = EnvHandler(env_file)

    return _env_handler
