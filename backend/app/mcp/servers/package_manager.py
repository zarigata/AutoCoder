"""
Package Manager MCP Server.

Provides package management capabilities for:
- npm (Node.js)
- pip (Python)
- cargo (Rust)
- go modules (Go)
- maven/gradle (Java)

Operations:
- Install dependencies
- Uninstall dependencies
- Update dependencies
- Security audit
- List installed packages

Equivalent to npm, pip, cargo, go mod, maven.
"""

import asyncio
import json
import subprocess
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.mcp.base import MCPTool, MCPToolResult


class PackageManager(str, Enum):
    """Supported package managers."""
    NPM = "npm"
    YARN = "yarn"
    PNPM = "pnpm"
    PIP = "pip"
    POETRY = "poetry"
    CARGO = "cargo"
    GO = "go"
    MAVEN = "maven"
    GRADLE = "gradle"


class PackageManagerMCP:
    """
    Package Manager MCP Server.

    Provides safe package management operations with
    verification and vulnerability scanning.
    """

    def __init__(self, workspace_root: Optional[Path] = None):
        """
        Initialize package manager.

        Args:
            workspace_root: Root directory for package operations
        """
        self.workspace_root = workspace_root or Path.cwd()

    def get_tools(self) -> List[MCPTool]:
        """Get available package management tools."""
        return [
            MCPTool(
                name="pkg_install",
                description="Install package dependencies",
                input_schema={
                    "type": "object",
                    "properties": {
                        "package_manager": {
                            "type": "string",
                            "enum": ["npm", "yarn", "pnpm", "pip", "poetry", "cargo", "go"],
                            "description": "Package manager to use"
                        },
                        "packages": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Package names to install (empty for all from manifest)"
                        },
                        "dev": {
                            "type": "boolean",
                            "description": "Install as dev dependency",
                            "default": False
                        },
                        "version": {
                            "type": "string",
                            "description": "Specific version to install"
                        },
                        "working_dir": {
                            "type": "string",
                            "description": "Working directory (defaults to workspace root)"
                        }
                    },
                    "required": ["package_manager"]
                }
            ),
            MCPTool(
                name="pkg_uninstall",
                description="Uninstall package dependencies",
                input_schema={
                    "type": "object",
                    "properties": {
                        "package_manager": {
                            "type": "string",
                            "enum": ["npm", "yarn", "pnpm", "pip", "poetry", "cargo"],
                            "description": "Package manager to use"
                        },
                        "packages": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Package names to uninstall"
                        },
                        "working_dir": {
                            "type": "string",
                            "description": "Working directory"
                        }
                    },
                    "required": ["package_manager", "packages"]
                }
            ),
            MCPTool(
                name="pkg_update",
                description="Update package dependencies",
                input_schema={
                    "type": "object",
                    "properties": {
                        "package_manager": {
                            "type": "string",
                            "enum": ["npm", "yarn", "pnpm", "pip", "poetry", "cargo"],
                            "description": "Package manager to use"
                        },
                        "packages": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Specific packages to update (empty for all)"
                        },
                        "working_dir": {
                            "type": "string",
                            "description": "Working directory"
                        }
                    },
                    "required": ["package_manager"]
                }
            ),
            MCPTool(
                name="pkg_audit",
                description="Security audit of dependencies",
                input_schema={
                    "type": "object",
                    "properties": {
                        "package_manager": {
                            "type": "string",
                            "enum": ["npm", "yarn", "pip", "cargo"],
                            "description": "Package manager to use"
                        },
                        "fix": {
                            "type": "boolean",
                            "description": "Attempt to auto-fix vulnerabilities",
                            "default": False
                        },
                        "working_dir": {
                            "type": "string",
                            "description": "Working directory"
                        }
                    },
                    "required": ["package_manager"]
                }
            ),
            MCPTool(
                name="pkg_list",
                description="List installed packages",
                input_schema={
                    "type": "object",
                    "properties": {
                        "package_manager": {
                            "type": "string",
                            "enum": ["npm", "yarn", "pip", "poetry", "cargo"],
                            "description": "Package manager to use"
                        },
                        "outdated": {
                            "type": "boolean",
                            "description": "Show outdated packages only",
                            "default": False
                        },
                        "working_dir": {
                            "type": "string",
                            "description": "Working directory"
                        }
                    },
                    "required": ["package_manager"]
                }
            ),
        ]

    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolResult:
        """
        Execute a package management tool.

        Args:
            tool_name: Name of tool to execute
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        try:
            if tool_name == "pkg_install":
                return await self._install(arguments)
            elif tool_name == "pkg_uninstall":
                return await self._uninstall(arguments)
            elif tool_name == "pkg_update":
                return await self._update(arguments)
            elif tool_name == "pkg_audit":
                return await self._audit(arguments)
            elif tool_name == "pkg_list":
                return await self._list(arguments)
            else:
                return MCPToolResult(
                    success=False,
                    output="",
                    error=f"Unknown tool: {tool_name}"
                )
        except Exception as e:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Package operation failed: {str(e)}"
            )

    async def _install(self, args: Dict[str, Any]) -> MCPToolResult:
        """Install packages."""
        pkg_mgr = PackageManager(args["package_manager"])
        packages = args.get("packages", [])
        dev = args.get("dev", False)
        version = args.get("version")
        working_dir = self._get_working_dir(args.get("working_dir"))

        # Build command
        cmd = []

        if pkg_mgr == PackageManager.NPM:
            cmd = ["npm", "install"]
            if dev:
                cmd.append("--save-dev")
            if packages:
                for pkg in packages:
                    if version:
                        cmd.append(f"{pkg}@{version}")
                    else:
                        cmd.append(pkg)

        elif pkg_mgr == PackageManager.YARN:
            cmd = ["yarn", "add"]
            if dev:
                cmd.append("--dev")
            cmd.extend(packages)

        elif pkg_mgr == PackageManager.PNPM:
            cmd = ["pnpm", "add"]
            if dev:
                cmd.append("--save-dev")
            cmd.extend(packages)

        elif pkg_mgr == PackageManager.PIP:
            cmd = ["pip", "install"]
            if packages:
                for pkg in packages:
                    if version:
                        cmd.append(f"{pkg}=={version}")
                    else:
                        cmd.append(pkg)
            else:
                # Install from requirements.txt
                if (working_dir / "requirements.txt").exists():
                    cmd.extend(["-r", "requirements.txt"])
                else:
                    return MCPToolResult(
                        success=False,
                        output="",
                        error="No packages specified and no requirements.txt found"
                    )

        elif pkg_mgr == PackageManager.POETRY:
            cmd = ["poetry", "add"]
            if dev:
                cmd.append("--group=dev")
            cmd.extend(packages)

        elif pkg_mgr == PackageManager.CARGO:
            cmd = ["cargo", "add"]
            cmd.extend(packages)

        elif pkg_mgr == PackageManager.GO:
            cmd = ["go", "get"]
            cmd.extend(packages)

        else:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Package manager not supported: {pkg_mgr}"
            )

        # Execute command
        result = await self._run_command(cmd, working_dir)

        if result["success"]:
            installed = packages if packages else "all dependencies"
            return MCPToolResult(
                success=True,
                output=f"Successfully installed: {installed}\n\n{result['output']}",
                metadata={
                    "package_manager": pkg_mgr.value,
                    "packages": packages,
                    "dev": dev
                }
            )
        else:
            return MCPToolResult(
                success=False,
                output=result["output"],
                error=result["error"]
            )

    async def _uninstall(self, args: Dict[str, Any]) -> MCPToolResult:
        """Uninstall packages."""
        pkg_mgr = PackageManager(args["package_manager"])
        packages = args["packages"]
        working_dir = self._get_working_dir(args.get("working_dir"))

        cmd = []

        if pkg_mgr == PackageManager.NPM:
            cmd = ["npm", "uninstall"] + packages

        elif pkg_mgr == PackageManager.YARN:
            cmd = ["yarn", "remove"] + packages

        elif pkg_mgr == PackageManager.PNPM:
            cmd = ["pnpm", "remove"] + packages

        elif pkg_mgr == PackageManager.PIP:
            cmd = ["pip", "uninstall", "-y"] + packages

        elif pkg_mgr == PackageManager.POETRY:
            cmd = ["poetry", "remove"] + packages

        elif pkg_mgr == PackageManager.CARGO:
            cmd = ["cargo", "remove"] + packages

        else:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Uninstall not supported for: {pkg_mgr}"
            )

        result = await self._run_command(cmd, working_dir)

        if result["success"]:
            return MCPToolResult(
                success=True,
                output=f"Successfully uninstalled: {', '.join(packages)}\n\n{result['output']}",
                metadata={"package_manager": pkg_mgr.value, "packages": packages}
            )
        else:
            return MCPToolResult(
                success=False,
                output=result["output"],
                error=result["error"]
            )

    async def _update(self, args: Dict[str, Any]) -> MCPToolResult:
        """Update packages."""
        pkg_mgr = PackageManager(args["package_manager"])
        packages = args.get("packages", [])
        working_dir = self._get_working_dir(args.get("working_dir"))

        cmd = []

        if pkg_mgr == PackageManager.NPM:
            cmd = ["npm", "update"]
            if packages:
                cmd.extend(packages)

        elif pkg_mgr == PackageManager.YARN:
            cmd = ["yarn", "upgrade"]
            if packages:
                cmd.extend(packages)

        elif pkg_mgr == PackageManager.PNPM:
            cmd = ["pnpm", "update"]
            if packages:
                cmd.extend(packages)

        elif pkg_mgr == PackageManager.PIP:
            if packages:
                cmd = ["pip", "install", "--upgrade"] + packages
            else:
                return MCPToolResult(
                    success=False,
                    output="",
                    error="pip requires specific packages for update"
                )

        elif pkg_mgr == PackageManager.POETRY:
            cmd = ["poetry", "update"]
            if packages:
                cmd.extend(packages)

        elif pkg_mgr == PackageManager.CARGO:
            cmd = ["cargo", "update"]
            if packages:
                cmd.extend(packages)

        else:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Update not supported for: {pkg_mgr}"
            )

        result = await self._run_command(cmd, working_dir)

        if result["success"]:
            updated = packages if packages else "all packages"
            return MCPToolResult(
                success=True,
                output=f"Successfully updated: {updated}\n\n{result['output']}",
                metadata={"package_manager": pkg_mgr.value, "packages": packages}
            )
        else:
            return MCPToolResult(
                success=False,
                output=result["output"],
                error=result["error"]
            )

    async def _audit(self, args: Dict[str, Any]) -> MCPToolResult:
        """Security audit of dependencies."""
        pkg_mgr = PackageManager(args["package_manager"])
        fix = args.get("fix", False)
        working_dir = self._get_working_dir(args.get("working_dir"))

        cmd = []

        if pkg_mgr == PackageManager.NPM:
            if fix:
                cmd = ["npm", "audit", "fix"]
            else:
                cmd = ["npm", "audit", "--json"]

        elif pkg_mgr == PackageManager.YARN:
            cmd = ["yarn", "audit", "--json"]

        elif pkg_mgr == PackageManager.PIP:
            # Use pip-audit if available
            cmd = ["pip-audit", "--format=json"]

        elif pkg_mgr == PackageManager.CARGO:
            cmd = ["cargo", "audit"]

        else:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Audit not supported for: {pkg_mgr}"
            )

        result = await self._run_command(cmd, working_dir)

        # Parse audit results
        if result["success"] or result["returncode"] != 0:  # Audit may return non-zero with vulnerabilities
            try:
                if pkg_mgr in [PackageManager.NPM, PackageManager.YARN]:
                    audit_data = json.loads(result["output"])
                    vulnerabilities = audit_data.get("metadata", {}).get("vulnerabilities", {})

                    output = "Security Audit Results\n\n"
                    output += f"Total vulnerabilities: {sum(vulnerabilities.values())}\n"

                    for severity, count in vulnerabilities.items():
                        if count > 0:
                            output += f"  {severity}: {count}\n"

                    if sum(vulnerabilities.values()) == 0:
                        output = "No vulnerabilities found"

                    return MCPToolResult(
                        success=sum(vulnerabilities.values()) == 0,
                        output=output,
                        metadata={"vulnerabilities": vulnerabilities}
                    )
                else:
                    # Plain text output
                    return MCPToolResult(
                        success=True,
                        output=result["output"],
                        metadata={"raw_output": result["output"]}
                    )

            except json.JSONDecodeError:
                # Fallback to plain text
                return MCPToolResult(
                    success=True,
                    output=result["output"],
                    metadata={"raw_output": result["output"]}
                )
        else:
            return MCPToolResult(
                success=False,
                output=result["output"],
                error=result["error"]
            )

    async def _list(self, args: Dict[str, Any]) -> MCPToolResult:
        """List installed packages."""
        pkg_mgr = PackageManager(args["package_manager"])
        outdated = args.get("outdated", False)
        working_dir = self._get_working_dir(args.get("working_dir"))

        cmd = []

        if pkg_mgr == PackageManager.NPM:
            if outdated:
                cmd = ["npm", "outdated", "--json"]
            else:
                cmd = ["npm", "list", "--json", "--depth=0"]

        elif pkg_mgr == PackageManager.YARN:
            if outdated:
                cmd = ["yarn", "outdated", "--json"]
            else:
                cmd = ["yarn", "list", "--depth=0"]

        elif pkg_mgr == PackageManager.PIP:
            if outdated:
                cmd = ["pip", "list", "--outdated", "--format=json"]
            else:
                cmd = ["pip", "list", "--format=json"]

        elif pkg_mgr == PackageManager.POETRY:
            if outdated:
                cmd = ["poetry", "show", "--outdated"]
            else:
                cmd = ["poetry", "show"]

        elif pkg_mgr == PackageManager.CARGO:
            cmd = ["cargo", "tree", "--depth=1"]

        else:
            return MCPToolResult(
                success=False,
                output="",
                error=f"List not supported for: {pkg_mgr}"
            )

        result = await self._run_command(cmd, working_dir)

        if result["success"]:
            # Try to parse JSON if available
            try:
                if pkg_mgr in [PackageManager.NPM, PackageManager.PIP]:
                    packages = json.loads(result["output"])
                    output = json.dumps(packages, indent=2)
                else:
                    output = result["output"]

                return MCPToolResult(
                    success=True,
                    output=output,
                    metadata={"package_manager": pkg_mgr.value, "outdated": outdated}
                )
            except json.JSONDecodeError:
                return MCPToolResult(
                    success=True,
                    output=result["output"],
                    metadata={"package_manager": pkg_mgr.value, "outdated": outdated}
                )
        else:
            return MCPToolResult(
                success=False,
                output=result["output"],
                error=result["error"]
            )

    async def _run_command(
        self,
        cmd: List[str],
        working_dir: Path,
        timeout: int = 300
    ) -> Dict[str, Any]:
        """
        Run package manager command.

        Args:
            cmd: Command to run
            working_dir: Working directory
            timeout: Timeout in seconds

        Returns:
            Command result
        """
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(working_dir)
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )

                output = stdout.decode() if stdout else ""
                error = stderr.decode() if stderr else ""

                return {
                    "success": process.returncode == 0,
                    "returncode": process.returncode,
                    "output": output,
                    "error": error,
                    "command": " ".join(cmd)
                }

            except asyncio.TimeoutError:
                process.kill()
                return {
                    "success": False,
                    "returncode": -1,
                    "output": "",
                    "error": f"Command timed out after {timeout}s",
                    "command": " ".join(cmd)
                }

        except FileNotFoundError:
            return {
                "success": False,
                "returncode": -1,
                "output": "",
                "error": f"Package manager not found: {cmd[0]}",
                "command": " ".join(cmd)
            }
        except Exception as e:
            return {
                "success": False,
                "returncode": -1,
                "output": "",
                "error": str(e),
                "command": " ".join(cmd)
            }

    def _get_working_dir(self, working_dir: Optional[str]) -> Path:
        """Get and validate working directory."""
        if working_dir:
            path = Path(working_dir)
        else:
            path = self.workspace_root

        # Ensure directory exists
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)

        return path


def get_package_manager_mcp() -> PackageManagerMCP:
    """Get Package Manager MCP instance."""
    return PackageManagerMCP()
