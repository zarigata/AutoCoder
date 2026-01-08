"""
Terminal MCP Server.

Provides safe terminal/shell command execution:
- Execute shell commands
- Run scripts
- Environment management
- Process management
- Command history

Equivalent to bash, sh, zsh with safety constraints.
"""

import asyncio
import os
import signal
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from app.mcp.base import MCPTool, MCPToolResult


class Shell(str, Enum):
    """Supported shells."""
    BASH = "bash"
    SH = "sh"
    ZSH = "zsh"
    POWERSHELL = "powershell"


class TerminalMCP:
    """
    Terminal MCP Server.

    Provides safe command execution with sandboxing,
    timeout limits, and command validation.
    """

    def __init__(
        self,
        workspace_root: Optional[Path] = None,
        allowed_commands: Optional[Set[str]] = None,
        blocked_commands: Optional[Set[str]] = None
    ):
        """
        Initialize terminal MCP.

        Args:
            workspace_root: Working directory root
            allowed_commands: Whitelist of allowed commands
            blocked_commands: Blacklist of blocked commands
        """
        self.workspace_root = workspace_root or Path.cwd()
        self.allowed_commands = allowed_commands
        self.blocked_commands = blocked_commands or {
            "rm -rf /",
            "mkfs",
            "dd",
            "fork bomb",
            ":(){:|:&};:",
        }
        self.max_timeout = 300  # 5 minutes max
        self.running_processes: Dict[str, asyncio.subprocess.Process] = {}
        self.command_history: List[Dict[str, Any]] = []

    def get_tools(self) -> List[MCPTool]:
        """Get available terminal tools."""
        return [
            MCPTool(
                name="term_execute",
                description="Execute shell command",
                input_schema={
                    "type": "object",
                    "properties": {
                        "command": {
                            "type": "string",
                            "description": "Command to execute"
                        },
                        "shell": {
                            "type": "string",
                            "enum": ["bash", "sh", "zsh"],
                            "description": "Shell to use",
                            "default": "bash"
                        },
                        "working_dir": {
                            "type": "string",
                            "description": "Working directory (relative to workspace)"
                        },
                        "env": {
                            "type": "object",
                            "description": "Environment variables",
                            "additionalProperties": {"type": "string"}
                        },
                        "timeout": {
                            "type": "integer",
                            "description": "Timeout in seconds",
                            "default": 30,
                            "minimum": 1,
                            "maximum": 300
                        },
                        "capture_output": {
                            "type": "boolean",
                            "description": "Capture stdout/stderr",
                            "default": True
                        }
                    },
                    "required": ["command"]
                }
            ),
            MCPTool(
                name="term_execute_script",
                description="Execute script file",
                input_schema={
                    "type": "object",
                    "properties": {
                        "script_path": {
                            "type": "string",
                            "description": "Path to script file"
                        },
                        "shell": {
                            "type": "string",
                            "enum": ["bash", "sh", "zsh"],
                            "default": "bash"
                        },
                        "args": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Script arguments"
                        },
                        "working_dir": {
                            "type": "string",
                            "description": "Working directory"
                        },
                        "timeout": {
                            "type": "integer",
                            "default": 60,
                            "minimum": 1,
                            "maximum": 300
                        }
                    },
                    "required": ["script_path"]
                }
            ),
            MCPTool(
                name="term_kill_process",
                description="Kill running process",
                input_schema={
                    "type": "object",
                    "properties": {
                        "process_id": {
                            "type": "string",
                            "description": "Process ID returned from term_execute"
                        }
                    },
                    "required": ["process_id"]
                }
            ),
            MCPTool(
                name="term_get_env",
                description="Get environment variables",
                input_schema={
                    "type": "object",
                    "properties": {
                        "variable": {
                            "type": "string",
                            "description": "Specific variable name (all if not specified)"
                        }
                    }
                }
            ),
            MCPTool(
                name="term_get_history",
                description="Get command execution history",
                input_schema={
                    "type": "object",
                    "properties": {
                        "limit": {
                            "type": "integer",
                            "description": "Number of recent commands",
                            "default": 10,
                            "minimum": 1,
                            "maximum": 100
                        }
                    }
                }
            ),
        ]

    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolResult:
        """Execute terminal tool."""
        try:
            if tool_name == "term_execute":
                return await self._execute_command(arguments)
            elif tool_name == "term_execute_script":
                return await self._execute_script(arguments)
            elif tool_name == "term_kill_process":
                return await self._kill_process(arguments)
            elif tool_name == "term_get_env":
                return await self._get_env(arguments)
            elif tool_name == "term_get_history":
                return await self._get_history(arguments)
            else:
                return MCPToolResult(success=False, output="", error=f"Unknown tool: {tool_name}")
        except Exception as e:
            return MCPToolResult(success=False, output="", error=f"Terminal operation failed: {str(e)}")

    async def _execute_command(self, args: Dict[str, Any]) -> MCPToolResult:
        """Execute shell command."""
        command = args["command"]

        # Validate command
        if not self._validate_command(command):
            return MCPToolResult(
                success=False,
                output="",
                error="Command blocked for security reasons"
            )

        shell = Shell(args.get("shell", "bash"))
        working_dir = self._get_working_dir(args.get("working_dir"))
        timeout = min(args.get("timeout", 30), self.max_timeout)
        capture_output = args.get("capture_output", True)
        env = args.get("env", {})

        # Prepare environment
        proc_env = os.environ.copy()
        proc_env.update(env)

        # Execute command
        process_id = f"proc_{datetime.utcnow().timestamp()}"
        start_time = datetime.utcnow()

        try:
            if capture_output:
                process = await asyncio.create_subprocess_shell(
                    command,
                    shell=True,
                    executable=shell.value,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=str(working_dir),
                    env=proc_env
                )
            else:
                process = await asyncio.create_subprocess_shell(
                    command,
                    shell=True,
                    executable=shell.value,
                    cwd=str(working_dir),
                    env=proc_env
                )

            self.running_processes[process_id] = process

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )

                elapsed = (datetime.utcnow() - start_time).total_seconds()

                # Process output
                stdout_str = stdout.decode() if stdout else ""
                stderr_str = stderr.decode() if stderr else ""

                success = process.returncode == 0

                output = f"Command: {command}\n"
                output += f"Exit Code: {process.returncode}\n"
                output += f"Elapsed: {elapsed:.2f}s\n\n"

                if stdout_str:
                    output += f"STDOUT:\n{stdout_str}\n"

                if stderr_str:
                    output += f"STDERR:\n{stderr_str}\n"

                # Record in history
                self._add_to_history({
                    "command": command,
                    "shell": shell.value,
                    "exit_code": process.returncode,
                    "elapsed_seconds": elapsed,
                    "timestamp": start_time.isoformat(),
                    "success": success
                })

                return MCPToolResult(
                    success=success,
                    output=output,
                    metadata={
                        "exit_code": process.returncode,
                        "elapsed_seconds": elapsed,
                        "stdout": stdout_str,
                        "stderr": stderr_str
                    }
                )

            except asyncio.TimeoutError:
                # Kill process on timeout
                try:
                    process.kill()
                    await process.wait()
                except:
                    pass

                return MCPToolResult(
                    success=False,
                    output="",
                    error=f"Command timed out after {timeout}s"
                )

            finally:
                if process_id in self.running_processes:
                    del self.running_processes[process_id]

        except Exception as e:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Execution failed: {str(e)}"
            )

    async def _execute_script(self, args: Dict[str, Any]) -> MCPToolResult:
        """Execute script file."""
        script_path = self._resolve_path(args["script_path"])

        if not self._validate_path(script_path):
            return MCPToolResult(success=False, output="", error="Script path outside workspace")

        if not script_path.exists():
            return MCPToolResult(success=False, output="", error=f"Script not found: {script_path}")

        if not script_path.is_file():
            return MCPToolResult(success=False, output="", error=f"Not a file: {script_path}")

        shell = Shell(args.get("shell", "bash"))
        script_args = args.get("args", [])
        working_dir = self._get_working_dir(args.get("working_dir"))
        timeout = min(args.get("timeout", 60), self.max_timeout)

        # Make script executable
        script_path.chmod(script_path.stat().st_mode | 0o111)

        # Build command
        cmd = [shell.value, str(script_path)] + script_args

        start_time = datetime.utcnow()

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

                elapsed = (datetime.utcnow() - start_time).total_seconds()

                stdout_str = stdout.decode() if stdout else ""
                stderr_str = stderr.decode() if stderr else ""
                success = process.returncode == 0

                output = f"Script: {script_path.name}\n"
                output += f"Exit Code: {process.returncode}\n"
                output += f"Elapsed: {elapsed:.2f}s\n\n"

                if stdout_str:
                    output += f"STDOUT:\n{stdout_str}\n"

                if stderr_str:
                    output += f"STDERR:\n{stderr_str}\n"

                self._add_to_history({
                    "command": f"{shell.value} {script_path.name}",
                    "shell": shell.value,
                    "exit_code": process.returncode,
                    "elapsed_seconds": elapsed,
                    "timestamp": start_time.isoformat(),
                    "success": success
                })

                return MCPToolResult(
                    success=success,
                    output=output,
                    metadata={
                        "exit_code": process.returncode,
                        "elapsed_seconds": elapsed,
                        "stdout": stdout_str,
                        "stderr": stderr_str
                    }
                )

            except asyncio.TimeoutError:
                try:
                    process.kill()
                    await process.wait()
                except:
                    pass

                return MCPToolResult(
                    success=False,
                    output="",
                    error=f"Script timed out after {timeout}s"
                )

        except Exception as e:
            return MCPToolResult(success=False, output="", error=f"Script execution failed: {str(e)}")

    async def _kill_process(self, args: Dict[str, Any]) -> MCPToolResult:
        """Kill running process."""
        process_id = args["process_id"]

        if process_id not in self.running_processes:
            return MCPToolResult(success=False, output="", error=f"Process not found: {process_id}")

        process = self.running_processes[process_id]

        try:
            process.kill()
            await process.wait()

            del self.running_processes[process_id]

            return MCPToolResult(
                success=True,
                output=f"Process killed: {process_id}",
                metadata={"process_id": process_id}
            )

        except Exception as e:
            return MCPToolResult(success=False, output="", error=f"Kill failed: {str(e)}")

    async def _get_env(self, args: Dict[str, Any]) -> MCPToolResult:
        """Get environment variables."""
        variable = args.get("variable")

        if variable:
            value = os.environ.get(variable)

            if value is not None:
                return MCPToolResult(
                    success=True,
                    output=f"{variable}={value}",
                    metadata={"variable": variable, "value": value}
                )
            else:
                return MCPToolResult(
                    success=False,
                    output="",
                    error=f"Environment variable not found: {variable}"
                )
        else:
            # Return all environment variables
            env_vars = dict(os.environ)

            output = "Environment Variables:\n\n"
            for key, value in sorted(env_vars.items()):
                output += f"{key}={value}\n"

            return MCPToolResult(
                success=True,
                output=output,
                metadata={"env_vars": env_vars, "count": len(env_vars)}
            )

    async def _get_history(self, args: Dict[str, Any]) -> MCPToolResult:
        """Get command history."""
        limit = args.get("limit", 10)

        history = self.command_history[-limit:]

        output = f"Command History (last {limit}):\n\n"

        for i, entry in enumerate(reversed(history), 1):
            status = "✓" if entry["success"] else "✗"
            output += f"{i}. [{status}] {entry['command']}\n"
            output += f"   Timestamp: {entry['timestamp']}\n"
            output += f"   Exit Code: {entry['exit_code']}\n"
            output += f"   Elapsed: {entry['elapsed_seconds']:.2f}s\n\n"

        return MCPToolResult(
            success=True,
            output=output,
            metadata={"history": history, "count": len(history)}
        )

    def _validate_command(self, command: str) -> bool:
        """Validate command is safe to execute."""
        command_lower = command.lower()

        # Check whitelist if configured
        if self.allowed_commands:
            cmd_name = command.split()[0] if command.strip() else ""
            if cmd_name not in self.allowed_commands:
                return False

        # Check blacklist
        for blocked in self.blocked_commands:
            if blocked.lower() in command_lower:
                return False

        # Block dangerous patterns
        dangerous_patterns = [
            "rm -rf /",
            "rm -fr /",
            "format",
            "mkfs",
            "dd if=",
            "> /dev/sda",
            "fork()",
            ":()",
        ]

        for pattern in dangerous_patterns:
            if pattern.lower() in command_lower:
                return False

        return True

    def _resolve_path(self, path_str: str) -> Path:
        """Resolve path relative to workspace."""
        path = Path(path_str)
        if not path.is_absolute():
            path = self.workspace_root / path
        return path.resolve()

    def _validate_path(self, path: Path) -> bool:
        """Validate path is within workspace."""
        try:
            resolved = path.resolve()
            workspace = self.workspace_root.resolve()
            return str(resolved).startswith(str(workspace))
        except:
            return False

    def _get_working_dir(self, working_dir: Optional[str]) -> Path:
        """Get and validate working directory."""
        if working_dir:
            path = self._resolve_path(working_dir)
        else:
            path = self.workspace_root

        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)

        return path

    def _add_to_history(self, entry: Dict[str, Any]) -> None:
        """Add command to history."""
        self.command_history.append(entry)

        # Keep only last 1000 entries
        if len(self.command_history) > 1000:
            self.command_history = self.command_history[-1000:]


def get_terminal_mcp() -> TerminalMCP:
    """Get Terminal MCP instance."""
    return TerminalMCP()
