"""
Comprehensive tests for all MCP servers.

Tests all 6 MCP server implementations:
- Database Manager MCP
- API Testing MCP
- Code Analysis MCP
- Package Manager MCP
- File System MCP
- Terminal MCP
"""

import asyncio
import json
import tempfile
from pathlib import Path

import pytest

from app.mcp.servers.api_tester import APITesterMCP
from app.mcp.servers.code_analyzer import CodeAnalyzerMCP
from app.mcp.servers.database_manager import DatabaseManagerMCP
from app.mcp.servers.filesystem import FileSystemMCP
from app.mcp.servers.package_manager import PackageManagerMCP
from app.mcp.servers.terminal import TerminalMCP


class TestDatabaseManagerMCP:
    """Tests for Database Manager MCP."""

    @pytest.fixture
    async def db_mcp(self):
        """Create database manager instance."""
        return DatabaseManagerMCP()

    @pytest.mark.asyncio
    async def test_get_tools(self, db_mcp):
        """Test get_tools returns all database tools."""
        tools = db_mcp.get_tools()

        assert len(tools) >= 5
        tool_names = [t.name for t in tools]

        assert "db_connect" in tool_names
        assert "db_execute_query" in tool_names
        assert "db_inspect_schema" in tool_names
        assert "db_backup" in tool_names
        assert "db_disconnect" in tool_names

    @pytest.mark.asyncio
    async def test_sqlite_connection(self, db_mcp):
        """Test SQLite database connection."""
        result = await db_mcp.execute_tool(
            "db_connect",
            {
                "connection_name": "test_db",
                "db_type": "sqlite",
                "connection_string": ":memory:"
            }
        )

        assert result.success
        assert "test_db" in result.output
        assert "test_db" in db_mcp.connections

    @pytest.mark.asyncio
    async def test_sqlite_query(self, db_mcp):
        """Test SQLite query execution."""
        # Connect
        await db_mcp.execute_tool(
            "db_connect",
            {
                "connection_name": "test_db",
                "db_type": "sqlite",
                "connection_string": ":memory:"
            }
        )

        # Create table
        result = await db_mcp.execute_tool(
            "db_execute_query",
            {
                "connection_name": "test_db",
                "query": "CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)",
                "fetch": False
            }
        )

        assert result.success

        # Insert data
        result = await db_mcp.execute_tool(
            "db_execute_query",
            {
                "connection_name": "test_db",
                "query": "INSERT INTO users (name) VALUES ('Alice')",
                "fetch": False
            }
        )

        assert result.success

        # Query data
        result = await db_mcp.execute_tool(
            "db_execute_query",
            {
                "connection_name": "test_db",
                "query": "SELECT * FROM users",
                "fetch": True
            }
        )

        assert result.success
        data = json.loads(result.output)
        assert len(data) == 1
        assert data[0]["name"] == "Alice"


class TestAPITesterMCP:
    """Tests for API Testing MCP."""

    @pytest.fixture
    async def api_mcp(self):
        """Create API tester instance."""
        return APITesterMCP()

    @pytest.mark.asyncio
    async def test_get_tools(self, api_mcp):
        """Test get_tools returns all API tools."""
        tools = api_mcp.get_tools()

        assert len(tools) >= 4
        tool_names = [t.name for t in tools]

        assert "http_request" in tool_names
        assert "api_validate_response" in tool_names
        assert "api_performance_test" in tool_names
        assert "api_generate_test" in tool_names

    @pytest.mark.asyncio
    async def test_http_get_request(self, api_mcp):
        """Test HTTP GET request."""
        result = await api_mcp.execute_tool(
            "http_request",
            {
                "url": "https://httpbin.org/get",
                "method": "GET"
            }
        )

        assert result.success
        assert result.metadata["status_code"] == 200
        assert "httpbin.org" in result.metadata["url"]

    @pytest.mark.asyncio
    async def test_http_post_request(self, api_mcp):
        """Test HTTP POST request."""
        result = await api_mcp.execute_tool(
            "http_request",
            {
                "url": "https://httpbin.org/post",
                "method": "POST",
                "body": {"test": "data"}
            }
        )

        assert result.success
        assert result.metadata["status_code"] == 200

    @pytest.mark.asyncio
    async def test_url_validation(self, api_mcp):
        """Test URL validation blocks invalid URLs."""
        result = await api_mcp.execute_tool(
            "http_request",
            {
                "url": "not-a-valid-url",
                "method": "GET"
            }
        )

        assert not result.success
        assert "Invalid URL" in result.error


class TestCodeAnalyzerMCP:
    """Tests for Code Analysis MCP."""

    @pytest.fixture
    async def code_mcp(self, tmp_path):
        """Create code analyzer instance."""
        return CodeAnalyzerMCP(workspace_root=tmp_path)

    @pytest.mark.asyncio
    async def test_get_tools(self, code_mcp):
        """Test get_tools returns all code analysis tools."""
        tools = code_mcp.get_tools()

        assert len(tools) >= 5
        tool_names = [t.name for t in tools]

        assert "code_lint" in tool_names
        assert "code_format" in tool_names
        assert "code_analyze_complexity" in tool_names
        assert "code_detect_smells" in tool_names
        assert "code_security_scan" in tool_names

    @pytest.mark.asyncio
    async def test_detect_code_smells(self, code_mcp, tmp_path):
        """Test code smell detection."""
        # Create test file with code smells
        test_file = tmp_path / "test.py"
        test_file.write_text("""
def long_function():
    # This function has too many lines
    x = 1
    y = 2
    z = 3
    # ... imagine 50+ more lines
    a = 100  # Magic number
    b = 200  # Magic number
    return a + b

def many_params(a, b, c, d, e, f, g, h):
    # Too many parameters
    return a + b + c + d + e + f + g + h
""")

        result = await code_mcp.execute_tool(
            "code_detect_smells",
            {
                "file_path": str(test_file),
                "language": "python"
            }
        )

        assert not result.success  # Should find smells
        assert result.metadata["count"] > 0

    @pytest.mark.asyncio
    async def test_path_validation(self, code_mcp, tmp_path):
        """Test path validation prevents directory traversal."""
        result = await code_mcp.execute_tool(
            "code_lint",
            {
                "file_path": "../../../etc/passwd"
            }
        )

        assert not result.success
        assert "outside" in result.error.lower()


class TestPackageManagerMCP:
    """Tests for Package Manager MCP."""

    @pytest.fixture
    async def pkg_mcp(self, tmp_path):
        """Create package manager instance."""
        return PackageManagerMCP(workspace_root=tmp_path)

    @pytest.mark.asyncio
    async def test_get_tools(self, pkg_mcp):
        """Test get_tools returns all package management tools."""
        tools = pkg_mcp.get_tools()

        assert len(tools) >= 5
        tool_names = [t.name for t in tools]

        assert "pkg_install" in tool_names
        assert "pkg_uninstall" in tool_names
        assert "pkg_update" in tool_names
        assert "pkg_audit" in tool_names
        assert "pkg_list" in tool_names

    @pytest.mark.asyncio
    async def test_list_packages_pip(self, pkg_mcp):
        """Test listing installed pip packages."""
        result = await pkg_mcp.execute_tool(
            "pkg_list",
            {
                "package_manager": "pip"
            }
        )

        # Should succeed, or fail gracefully if pip is not installed
        assert result.success or "not found" in result.error.lower()


class TestFileSystemMCP:
    """Tests for File System MCP."""

    @pytest.fixture
    async def fs_mcp(self, tmp_path):
        """Create filesystem MCP instance."""
        return FileSystemMCP(workspace_root=tmp_path)

    @pytest.mark.asyncio
    async def test_get_tools(self, fs_mcp):
        """Test get_tools returns all filesystem tools."""
        tools = fs_mcp.get_tools()

        assert len(tools) >= 9
        tool_names = [t.name for t in tools]

        assert "fs_read_file" in tool_names
        assert "fs_write_file" in tool_names
        assert "fs_list_directory" in tool_names
        assert "fs_create_directory" in tool_names
        assert "fs_delete" in tool_names
        assert "fs_copy" in tool_names
        assert "fs_move" in tool_names
        assert "fs_get_metadata" in tool_names
        assert "fs_search" in tool_names

    @pytest.mark.asyncio
    async def test_write_read_file(self, fs_mcp, tmp_path):
        """Test file write and read operations."""
        # Write file
        content = "Hello, World!"
        result = await fs_mcp.execute_tool(
            "fs_write_file",
            {
                "path": "test.txt",
                "content": content
            }
        )

        assert result.success

        # Read file
        result = await fs_mcp.execute_tool(
            "fs_read_file",
            {
                "path": "test.txt"
            }
        )

        assert result.success
        assert result.output == content

    @pytest.mark.asyncio
    async def test_list_directory(self, fs_mcp, tmp_path):
        """Test directory listing."""
        # Create some files
        (tmp_path / "file1.txt").write_text("test1")
        (tmp_path / "file2.txt").write_text("test2")
        (tmp_path / "subdir").mkdir()

        result = await fs_mcp.execute_tool(
            "fs_list_directory",
            {
                "path": "."
            }
        )

        assert result.success
        assert result.metadata["count"] == 3

    @pytest.mark.asyncio
    async def test_copy_file(self, fs_mcp, tmp_path):
        """Test file copy operation."""
        # Create source file
        source = tmp_path / "source.txt"
        source.write_text("test content")

        result = await fs_mcp.execute_tool(
            "fs_copy",
            {
                "source": "source.txt",
                "destination": "dest.txt"
            }
        )

        assert result.success
        assert (tmp_path / "dest.txt").exists()
        assert (tmp_path / "dest.txt").read_text() == "test content"

    @pytest.mark.asyncio
    async def test_sandboxing(self, fs_mcp, tmp_path):
        """Test sandboxing prevents access outside workspace."""
        result = await fs_mcp.execute_tool(
            "fs_read_file",
            {
                "path": "../../../etc/passwd"
            }
        )

        assert not result.success
        assert "outside" in result.error.lower()


class TestTerminalMCP:
    """Tests for Terminal MCP."""

    @pytest.fixture
    async def term_mcp(self, tmp_path):
        """Create terminal MCP instance."""
        return TerminalMCP(workspace_root=tmp_path)

    @pytest.mark.asyncio
    async def test_get_tools(self, term_mcp):
        """Test get_tools returns all terminal tools."""
        tools = term_mcp.get_tools()

        assert len(tools) >= 5
        tool_names = [t.name for t in tools]

        assert "term_execute" in tool_names
        assert "term_execute_script" in tool_names
        assert "term_kill_process" in tool_names
        assert "term_get_env" in tool_names
        assert "term_get_history" in tool_names

    @pytest.mark.asyncio
    async def test_execute_command(self, term_mcp):
        """Test command execution."""
        result = await term_mcp.execute_tool(
            "term_execute",
            {
                "command": "echo 'Hello from terminal'"
            }
        )

        assert result.success
        assert result.metadata["exit_code"] == 0
        assert "Hello from terminal" in result.metadata["stdout"]

    @pytest.mark.asyncio
    async def test_get_environment_variable(self, term_mcp):
        """Test getting environment variable."""
        result = await term_mcp.execute_tool(
            "term_get_env",
            {
                "variable": "PATH"
            }
        )

        assert result.success
        assert "PATH" in result.output

    @pytest.mark.asyncio
    async def test_command_validation(self, term_mcp):
        """Test dangerous commands are blocked."""
        result = await term_mcp.execute_tool(
            "term_execute",
            {
                "command": "rm -rf /"
            }
        )

        assert not result.success
        assert "blocked" in result.error.lower()

    @pytest.mark.asyncio
    async def test_command_timeout(self, term_mcp):
        """Test command timeout enforcement."""
        result = await term_mcp.execute_tool(
            "term_execute",
            {
                "command": "sleep 10",
                "timeout": 1
            }
        )

        assert not result.success
        assert "timed out" in result.error.lower()

    @pytest.mark.asyncio
    async def test_command_history(self, term_mcp):
        """Test command history tracking."""
        # Execute a command
        await term_mcp.execute_tool(
            "term_execute",
            {
                "command": "echo 'test'"
            }
        )

        # Get history
        result = await term_mcp.execute_tool(
            "term_get_history",
            {
                "limit": 10
            }
        )

        assert result.success
        assert result.metadata["count"] > 0


# Integration test
@pytest.mark.asyncio
async def test_all_mcps_initialization():
    """Test all MCPs can be initialized."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)

        # Initialize all MCPs
        mcps = [
            DatabaseManagerMCP(),
            APITesterMCP(),
            CodeAnalyzerMCP(workspace_root=tmp_path),
            PackageManagerMCP(workspace_root=tmp_path),
            FileSystemMCP(workspace_root=tmp_path),
            TerminalMCP(workspace_root=tmp_path),
        ]

        # Verify each has tools
        for mcp in mcps:
            tools = mcp.get_tools()
            assert len(tools) > 0
            assert all(hasattr(t, "name") for t in tools)
            assert all(hasattr(t, "description") for t in tools)
            assert all(hasattr(t, "input_schema") for t in tools)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
