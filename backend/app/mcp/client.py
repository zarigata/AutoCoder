"""
MCP Client - Interface for agents to interact with MCP tools.

Provides a simple client interface for agents to discover and execute
MCP tools without directly managing server instances.
"""

from typing import Any, Dict, List, Optional

from app.mcp.registry import get_mcp_registry


class MCPClient:
    """
    Client for interacting with MCP servers.

    Provides a simplified interface for agents to discover and
    execute MCP tools without managing server lifecycle.
    """

    def __init__(self):
        """Initialize MCP client."""
        self.registry = get_mcp_registry()

    async def list_tools(self, server_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List available tools.

        Args:
            server_name: If provided, list tools only from this server.
                        If None, list all tools from all servers.

        Returns:
            List of tool schemas
        """
        if server_name:
            server = self.registry.get_server(server_name)
            if not server:
                return []
            return server.list_tools()
        else:
            # List all tools from all servers
            all_tools = []
            tools_by_server = self.registry.list_all_tools()

            for server_name, tools in tools_by_server.items():
                for tool in tools:
                    # Add server name to tool schema
                    tool["server"] = server_name
                    all_tools.append(tool)

            return all_tools

    async def execute(
        self,
        tool_name: str,
        parameters: Optional[Dict[str, Any]] = None,
        server_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Execute an MCP tool.

        Args:
            tool_name: Name of tool to execute
            parameters: Tool parameters (default: {})
            server_name: Optional server name hint (for disambiguation)

        Returns:
            Tool execution result
        """
        params = parameters or {}

        if server_name:
            # Execute on specific server
            server = self.registry.get_server(server_name)
            if not server:
                return {
                    "success": False,
                    "error": f"Server '{server_name}' not found",
                }
            return await server.execute_tool(tool_name, **params)
        else:
            # Auto-route to correct server
            return await self.registry.execute_tool(tool_name, **params)

    async def get_tool_schema(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        Get schema for a specific tool.

        Args:
            tool_name: Name of tool

        Returns:
            Tool schema if found, None otherwise
        """
        return self.registry.get_tool_schema(tool_name)

    def is_tool_available(self, tool_name: str) -> bool:
        """
        Check if a tool is available.

        Args:
            tool_name: Name of tool

        Returns:
            True if tool is available, False otherwise
        """
        return self.registry.find_tool(tool_name) is not None

    async def list_servers(self) -> List[Dict[str, Any]]:
        """
        List all registered MCP servers.

        Returns:
            List of server info dictionaries
        """
        servers_info = self.registry.list_servers()
        return [
            {
                "name": info.name,
                "version": info.version,
                "description": info.description,
                "type": info.server_type.value,
                "status": info.status.value,
                "tool_count": len(info.tools),
                "tools": info.tools,
                "started_at": info.started_at.isoformat() if info.started_at else None,
                "error": info.error_message,
            }
            for info in servers_info
        ]

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get MCP system statistics.

        Returns:
            Dictionary with statistics
        """
        return self.registry.get_statistics()

    async def execute_batch(
        self, tool_calls: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Execute multiple tools in sequence.

        Args:
            tool_calls: List of tool calls, each with 'tool_name' and 'parameters'

        Returns:
            List of execution results
        """
        results = []

        for call in tool_calls:
            tool_name = call.get("tool_name")
            parameters = call.get("parameters", {})
            server_name = call.get("server_name")

            if not tool_name:
                results.append({
                    "success": False,
                    "error": "Missing tool_name in batch call",
                })
                continue

            result = await self.execute(
                tool_name=tool_name,
                parameters=parameters,
                server_name=server_name,
            )
            results.append(result)

        return results

    async def check_health(self, server_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Check health of MCP servers.

        Args:
            server_name: If provided, check only this server.
                        If None, check all servers.

        Returns:
            Health status information
        """
        if server_name:
            server = self.registry.get_server(server_name)
            if not server:
                return {
                    "server": server_name,
                    "healthy": False,
                    "error": "Server not found",
                }

            return {
                "server": server_name,
                "healthy": server.status.value == "running",
                "status": server.status.value,
                "tool_count": len(server.tools),
                "error": server.error_message,
            }
        else:
            # Check all servers
            servers_health = []
            for info in self.registry.list_servers():
                servers_health.append({
                    "server": info.name,
                    "healthy": info.status.value == "running",
                    "status": info.status.value,
                    "tool_count": len(info.tools),
                    "error": info.error_message,
                })

            all_healthy = all(s["healthy"] for s in servers_health)

            return {
                "healthy": all_healthy,
                "servers": servers_health,
                "total_servers": len(servers_health),
                "healthy_servers": sum(1 for s in servers_health if s["healthy"]),
            }


# Global client instance
_client = MCPClient()


def get_mcp_client() -> MCPClient:
    """
    Get the global MCP client instance.

    Returns:
        Global MCP client
    """
    return _client
