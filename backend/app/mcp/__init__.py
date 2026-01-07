"""
MCP (Model Context Protocol) Framework.

Extensible framework for adding custom tools and capabilities
to the autonomous code generation system through MCP servers.
"""

from app.mcp.base import (
    MCPServer,
    MCPServerFactory,
    MCPServerInfo,
    MCPStatus,
    MCPTool,
    MCPToolParameter,
    MCPToolType,
)
from app.mcp.client import MCPClient, get_mcp_client
from app.mcp.registry import MCPRegistry, get_mcp_registry

__all__ = [
    "MCPServer",
    "MCPServerFactory",
    "MCPServerInfo",
    "MCPStatus",
    "MCPTool",
    "MCPToolParameter",
    "MCPToolType",
    "MCPRegistry",
    "get_mcp_registry",
    "MCPClient",
    "get_mcp_client",
]
