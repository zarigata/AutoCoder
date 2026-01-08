"""
MCP Servers - Collection of built-in MCP server implementations.
"""

from app.mcp.servers.api_tester import APITesterMCP, get_api_tester_mcp
from app.mcp.servers.chrome_analyzer import ChromeAnalyzerServer, chrome_analyzer
from app.mcp.servers.code_analyzer import CodeAnalyzerMCP, get_code_analyzer_mcp
from app.mcp.servers.database_manager import DatabaseManagerMCP, get_database_manager_mcp
from app.mcp.servers.filesystem import FileSystemMCP, get_filesystem_mcp
from app.mcp.servers.package_manager import PackageManagerMCP, get_package_manager_mcp
from app.mcp.servers.terminal import TerminalMCP, get_terminal_mcp

__all__ = [
    # Chrome Analyzer
    "ChromeAnalyzerServer",
    "chrome_analyzer",
    # Database Manager
    "DatabaseManagerMCP",
    "get_database_manager_mcp",
    # API Tester
    "APITesterMCP",
    "get_api_tester_mcp",
    # Code Analyzer
    "CodeAnalyzerMCP",
    "get_code_analyzer_mcp",
    # Package Manager
    "PackageManagerMCP",
    "get_package_manager_mcp",
    # File System
    "FileSystemMCP",
    "get_filesystem_mcp",
    # Terminal
    "TerminalMCP",
    "get_terminal_mcp",
]
