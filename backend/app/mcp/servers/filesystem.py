"""
File System MCP Server.

Provides file system operations including:
- Read files
- Write files
- List directories
- Create/delete directories
- Copy/move files
- Search files
- File metadata

Safe, sandboxed file operations within workspace.
"""

import asyncio
import hashlib
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.mcp.base import MCPTool, MCPToolResult


class FileSystemMCP:
    """
    File System MCP Server.

    Provides sandboxed file system operations within workspace.
    """

    def __init__(self, workspace_root: Optional[Path] = None):
        """
        Initialize file system MCP.

        Args:
            workspace_root: Root directory (sandboxing boundary)
        """
        self.workspace_root = workspace_root or Path.cwd()
        self.max_file_size = 100 * 1024 * 1024  # 100MB

    def get_tools(self) -> List[MCPTool]:
        """Get available file system tools."""
        return [
            MCPTool(
                name="fs_read_file",
                description="Read file contents",
                input_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "File path"},
                        "encoding": {"type": "string", "description": "File encoding", "default": "utf-8"}
                    },
                    "required": ["path"]
                }
            ),
            MCPTool(
                name="fs_write_file",
                description="Write file contents",
                input_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "File path"},
                        "content": {"type": "string", "description": "File content"},
                        "encoding": {"type": "string", "default": "utf-8"},
                        "create_dirs": {"type": "boolean", "description": "Create parent directories", "default": True}
                    },
                    "required": ["path", "content"]
                }
            ),
            MCPTool(
                name="fs_list_directory",
                description="List directory contents",
                input_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Directory path", "default": "."},
                        "recursive": {"type": "boolean", "description": "List recursively", "default": False},
                        "pattern": {"type": "string", "description": "Glob pattern filter"}
                    }
                }
            ),
            MCPTool(
                name="fs_create_directory",
                description="Create directory",
                input_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Directory path"},
                        "parents": {"type": "boolean", "description": "Create parent directories", "default": True}
                    },
                    "required": ["path"]
                }
            ),
            MCPTool(
                name="fs_delete",
                description="Delete file or directory",
                input_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Path to delete"},
                        "recursive": {"type": "boolean", "description": "Delete directories recursively", "default": False}
                    },
                    "required": ["path"]
                }
            ),
            MCPTool(
                name="fs_copy",
                description="Copy file or directory",
                input_schema={
                    "type": "object",
                    "properties": {
                        "source": {"type": "string", "description": "Source path"},
                        "destination": {"type": "string", "description": "Destination path"}
                    },
                    "required": ["source", "destination"]
                }
            ),
            MCPTool(
                name="fs_move",
                description="Move/rename file or directory",
                input_schema={
                    "type": "object",
                    "properties": {
                        "source": {"type": "string", "description": "Source path"},
                        "destination": {"type": "string", "description": "Destination path"}
                    },
                    "required": ["source", "destination"]
                }
            ),
            MCPTool(
                name="fs_get_metadata",
                description="Get file/directory metadata",
                input_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "File/directory path"}
                    },
                    "required": ["path"]
                }
            ),
            MCPTool(
                name="fs_search",
                description="Search for files",
                input_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Search root path", "default": "."},
                        "pattern": {"type": "string", "description": "Filename pattern (glob)"},
                        "content": {"type": "string", "description": "Search file contents"},
                        "max_results": {"type": "integer", "description": "Maximum results", "default": 100}
                    }
                }
            ),
        ]

    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolResult:
        """Execute file system tool."""
        try:
            if tool_name == "fs_read_file":
                return await self._read_file(arguments)
            elif tool_name == "fs_write_file":
                return await self._write_file(arguments)
            elif tool_name == "fs_list_directory":
                return await self._list_directory(arguments)
            elif tool_name == "fs_create_directory":
                return await self._create_directory(arguments)
            elif tool_name == "fs_delete":
                return await self._delete(arguments)
            elif tool_name == "fs_copy":
                return await self._copy(arguments)
            elif tool_name == "fs_move":
                return await self._move(arguments)
            elif tool_name == "fs_get_metadata":
                return await self._get_metadata(arguments)
            elif tool_name == "fs_search":
                return await self._search(arguments)
            else:
                return MCPToolResult(success=False, output="", error=f"Unknown tool: {tool_name}")
        except Exception as e:
            return MCPToolResult(success=False, output="", error=f"File system operation failed: {str(e)}")

    async def _read_file(self, args: Dict[str, Any]) -> MCPToolResult:
        """Read file contents."""
        path = self._resolve_path(args["path"])
        encoding = args.get("encoding", "utf-8")

        if not self._validate_path(path):
            return MCPToolResult(success=False, output="", error="Path outside workspace")

        if not path.exists():
            return MCPToolResult(success=False, output="", error=f"File not found: {path}")

        if not path.is_file():
            return MCPToolResult(success=False, output="", error=f"Not a file: {path}")

        # Check file size
        if path.stat().st_size > self.max_file_size:
            return MCPToolResult(success=False, output="", error=f"File too large (max {self.max_file_size} bytes)")

        try:
            loop = asyncio.get_event_loop()
            content = await loop.run_in_executor(None, path.read_text, encoding)

            return MCPToolResult(
                success=True,
                output=content,
                metadata={"path": str(path), "size": path.stat().st_size}
            )
        except Exception as e:
            return MCPToolResult(success=False, output="", error=f"Read failed: {str(e)}")

    async def _write_file(self, args: Dict[str, Any]) -> MCPToolResult:
        """Write file contents."""
        path = self._resolve_path(args["path"])
        content = args["content"]
        encoding = args.get("encoding", "utf-8")
        create_dirs = args.get("create_dirs", True)

        if not self._validate_path(path):
            return MCPToolResult(success=False, output="", error="Path outside workspace")

        # Create parent directories if needed
        if create_dirs and not path.parent.exists():
            path.parent.mkdir(parents=True, exist_ok=True)

        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, path.write_text, content, encoding)

            return MCPToolResult(
                success=True,
                output=f"File written: {path}",
                metadata={"path": str(path), "size": len(content)}
            )
        except Exception as e:
            return MCPToolResult(success=False, output="", error=f"Write failed: {str(e)}")

    async def _list_directory(self, args: Dict[str, Any]) -> MCPToolResult:
        """List directory contents."""
        path = self._resolve_path(args.get("path", "."))
        recursive = args.get("recursive", False)
        pattern = args.get("pattern")

        if not self._validate_path(path):
            return MCPToolResult(success=False, output="", error="Path outside workspace")

        if not path.exists():
            return MCPToolResult(success=False, output="", error=f"Directory not found: {path}")

        if not path.is_dir():
            return MCPToolResult(success=False, output="", error=f"Not a directory: {path}")

        try:
            if recursive:
                if pattern:
                    files = list(path.rglob(pattern))
                else:
                    files = list(path.rglob("*"))
            else:
                if pattern:
                    files = list(path.glob(pattern))
                else:
                    files = list(path.iterdir())

            entries = []
            for file in sorted(files):
                relative = file.relative_to(path)
                entries.append({
                    "name": file.name,
                    "path": str(relative),
                    "type": "directory" if file.is_dir() else "file",
                    "size": file.stat().st_size if file.is_file() else None
                })

            output = f"Directory: {path}\n"
            output += f"Entries: {len(entries)}\n\n"

            for entry in entries:
                type_indicator = "d" if entry["type"] == "directory" else "f"
                size = f"{entry['size']:>10}" if entry['size'] is not None else "         -"
                output += f"[{type_indicator}] {size}  {entry['path']}\n"

            return MCPToolResult(
                success=True,
                output=output,
                metadata={"entries": entries, "count": len(entries)}
            )
        except Exception as e:
            return MCPToolResult(success=False, output="", error=f"List failed: {str(e)}")

    async def _create_directory(self, args: Dict[str, Any]) -> MCPToolResult:
        """Create directory."""
        path = self._resolve_path(args["path"])
        parents = args.get("parents", True)

        if not self._validate_path(path):
            return MCPToolResult(success=False, output="", error="Path outside workspace")

        try:
            path.mkdir(parents=parents, exist_ok=True)

            return MCPToolResult(
                success=True,
                output=f"Directory created: {path}",
                metadata={"path": str(path)}
            )
        except Exception as e:
            return MCPToolResult(success=False, output="", error=f"Create directory failed: {str(e)}")

    async def _delete(self, args: Dict[str, Any]) -> MCPToolResult:
        """Delete file or directory."""
        path = self._resolve_path(args["path"])
        recursive = args.get("recursive", False)

        if not self._validate_path(path):
            return MCPToolResult(success=False, output="", error="Path outside workspace")

        if not path.exists():
            return MCPToolResult(success=False, output="", error=f"Path not found: {path}")

        try:
            if path.is_file():
                path.unlink()
                return MCPToolResult(success=True, output=f"File deleted: {path}")
            elif path.is_dir():
                if recursive:
                    shutil.rmtree(path)
                    return MCPToolResult(success=True, output=f"Directory deleted: {path}")
                else:
                    path.rmdir()
                    return MCPToolResult(success=True, output=f"Directory deleted: {path}")
        except Exception as e:
            return MCPToolResult(success=False, output="", error=f"Delete failed: {str(e)}")

    async def _copy(self, args: Dict[str, Any]) -> MCPToolResult:
        """Copy file or directory."""
        source = self._resolve_path(args["source"])
        destination = self._resolve_path(args["destination"])

        if not self._validate_path(source) or not self._validate_path(destination):
            return MCPToolResult(success=False, output="", error="Path outside workspace")

        if not source.exists():
            return MCPToolResult(success=False, output="", error=f"Source not found: {source}")

        try:
            if source.is_file():
                shutil.copy2(source, destination)
            else:
                shutil.copytree(source, destination)

            return MCPToolResult(
                success=True,
                output=f"Copied {source} to {destination}",
                metadata={"source": str(source), "destination": str(destination)}
            )
        except Exception as e:
            return MCPToolResult(success=False, output="", error=f"Copy failed: {str(e)}")

    async def _move(self, args: Dict[str, Any]) -> MCPToolResult:
        """Move/rename file or directory."""
        source = self._resolve_path(args["source"])
        destination = self._resolve_path(args["destination"])

        if not self._validate_path(source) or not self._validate_path(destination):
            return MCPToolResult(success=False, output="", error="Path outside workspace")

        if not source.exists():
            return MCPToolResult(success=False, output="", error=f"Source not found: {source}")

        try:
            shutil.move(str(source), str(destination))

            return MCPToolResult(
                success=True,
                output=f"Moved {source} to {destination}",
                metadata={"source": str(source), "destination": str(destination)}
            )
        except Exception as e:
            return MCPToolResult(success=False, output="", error=f"Move failed: {str(e)}")

    async def _get_metadata(self, args: Dict[str, Any]) -> MCPToolResult:
        """Get file/directory metadata."""
        path = self._resolve_path(args["path"])

        if not self._validate_path(path):
            return MCPToolResult(success=False, output="", error="Path outside workspace")

        if not path.exists():
            return MCPToolResult(success=False, output="", error=f"Path not found: {path}")

        try:
            stat = path.stat()
            metadata = {
                "path": str(path),
                "name": path.name,
                "type": "directory" if path.is_dir() else "file",
                "size": stat.st_size,
                "created": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "permissions": oct(stat.st_mode)[-3:],
            }

            # Add file hash for files
            if path.is_file() and stat.st_size < self.max_file_size:
                loop = asyncio.get_event_loop()
                content = await loop.run_in_executor(None, path.read_bytes)
                metadata["md5"] = hashlib.md5(content).hexdigest()
                metadata["sha256"] = hashlib.sha256(content).hexdigest()

            import json
            output = json.dumps(metadata, indent=2)

            return MCPToolResult(success=True, output=output, metadata=metadata)
        except Exception as e:
            return MCPToolResult(success=False, output="", error=f"Get metadata failed: {str(e)}")

    async def _search(self, args: Dict[str, Any]) -> MCPToolResult:
        """Search for files."""
        path = self._resolve_path(args.get("path", "."))
        pattern = args.get("pattern")
        content_search = args.get("content")
        max_results = args.get("max_results", 100)

        if not self._validate_path(path):
            return MCPToolResult(success=False, output="", error="Path outside workspace")

        if not path.exists():
            return MCPToolResult(success=False, output="", error=f"Path not found: {path}")

        results = []

        try:
            # Search by filename pattern
            if pattern:
                files = list(path.rglob(pattern))[:max_results]
                for file in files:
                    results.append({
                        "path": str(file.relative_to(path)),
                        "type": "directory" if file.is_dir() else "file",
                        "match_type": "filename"
                    })

            # Search by content
            if content_search:
                for file in path.rglob("*"):
                    if len(results) >= max_results:
                        break

                    if file.is_file() and file.stat().st_size < self.max_file_size:
                        try:
                            text = file.read_text(errors="ignore")
                            if content_search.lower() in text.lower():
                                results.append({
                                    "path": str(file.relative_to(path)),
                                    "type": "file",
                                    "match_type": "content"
                                })
                        except:
                            pass  # Skip binary files

            output = f"Search Results ({len(results)} matches)\n\n"
            for result in results:
                output += f"[{result['match_type']}] {result['path']}\n"

            return MCPToolResult(
                success=True,
                output=output,
                metadata={"results": results, "count": len(results)}
            )
        except Exception as e:
            return MCPToolResult(success=False, output="", error=f"Search failed: {str(e)}")

    def _resolve_path(self, path_str: str) -> Path:
        """Resolve path relative to workspace root."""
        path = Path(path_str)
        if not path.is_absolute():
            path = self.workspace_root / path
        return path.resolve()

    def _validate_path(self, path: Path) -> bool:
        """Validate path is within workspace (sandboxing)."""
        try:
            resolved = path.resolve()
            workspace = self.workspace_root.resolve()
            return str(resolved).startswith(str(workspace))
        except:
            return False


def get_filesystem_mcp() -> FileSystemMCP:
    """Get File System MCP instance."""
    return FileSystemMCP()
