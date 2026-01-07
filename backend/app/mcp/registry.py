"""
MCP Registry - Manages collection of MCP servers.

Provides centralized management for all MCP servers in the system,
including lifecycle management, tool discovery, and execution routing.
"""

from typing import Dict, List, Optional

from app.mcp.base import MCPServer, MCPServerInfo, MCPStatus, MCPToolType


class MCPRegistry:
    """
    Central registry for MCP servers.

    Manages the lifecycle and execution of multiple MCP servers,
    providing a unified interface for tool discovery and invocation.
    """

    def __init__(self):
        """Initialize the MCP registry."""
        self.servers: Dict[str, MCPServer] = {}
        self._tool_index: Dict[str, str] = {}  # tool_name -> server_name

    async def register_server(self, server: MCPServer, auto_start: bool = True):
        """
        Register and optionally start an MCP server.

        Args:
            server: MCP server instance
            auto_start: Whether to start the server immediately

        Raises:
            ValueError: If server with same name already registered
        """
        if server.name in self.servers:
            raise ValueError(f"MCP server '{server.name}' already registered")

        self.servers[server.name] = server

        if auto_start:
            await server.start()
            self._rebuild_tool_index()

        print(f"📝 Registered MCP server: {server.name}")

    async def unregister_server(self, server_name: str):
        """
        Unregister and stop an MCP server.

        Args:
            server_name: Name of server to unregister

        Raises:
            ValueError: If server not found
        """
        server = self.servers.get(server_name)

        if not server:
            raise ValueError(f"MCP server '{server_name}' not found")

        if server.status == MCPStatus.RUNNING:
            await server.stop()

        del self.servers[server_name]
        self._rebuild_tool_index()

        print(f"🗑️  Unregistered MCP server: {server_name}")

    async def start_server(self, server_name: str):
        """
        Start a registered MCP server.

        Args:
            server_name: Name of server to start

        Raises:
            ValueError: If server not found
        """
        server = self.servers.get(server_name)

        if not server:
            raise ValueError(f"MCP server '{server_name}' not found")

        await server.start()
        self._rebuild_tool_index()

    async def stop_server(self, server_name: str):
        """
        Stop a running MCP server.

        Args:
            server_name: Name of server to stop

        Raises:
            ValueError: If server not found
        """
        server = self.servers.get(server_name)

        if not server:
            raise ValueError(f"MCP server '{server_name}' not found")

        await server.stop()
        self._rebuild_tool_index()

    async def start_all(self):
        """Start all registered servers."""
        for server in self.servers.values():
            if server.status != MCPStatus.RUNNING:
                try:
                    await server.start()
                except Exception as e:
                    print(f"⚠️  Failed to start server '{server.name}': {e}")

        self._rebuild_tool_index()

    async def stop_all(self):
        """Stop all running servers."""
        for server in self.servers.values():
            if server.status == MCPStatus.RUNNING:
                try:
                    await server.stop()
                except Exception as e:
                    print(f"⚠️  Failed to stop server '{server.name}': {e}")

        self._tool_index.clear()

    def get_server(self, server_name: str) -> Optional[MCPServer]:
        """
        Get an MCP server by name.

        Args:
            server_name: Name of server

        Returns:
            MCP server if found, None otherwise
        """
        return self.servers.get(server_name)

    def list_servers(self) -> List[MCPServerInfo]:
        """
        List all registered servers.

        Returns:
            List of server info
        """
        return [server.get_info() for server in self.servers.values()]

    def get_servers_by_type(self, server_type: MCPToolType) -> List[MCPServer]:
        """
        Get all servers of a specific type.

        Args:
            server_type: Type of servers to retrieve

        Returns:
            List of matching servers
        """
        return [
            server
            for server in self.servers.values()
            if server.server_type == server_type
        ]

    def get_running_servers(self) -> List[MCPServer]:
        """
        Get all currently running servers.

        Returns:
            List of running servers
        """
        return [
            server
            for server in self.servers.values()
            if server.status == MCPStatus.RUNNING
        ]

    def list_all_tools(self) -> Dict[str, List[Dict]]:
        """
        List all tools from all running servers.

        Returns:
            Dictionary mapping server name to list of tool schemas
        """
        tools_by_server = {}

        for server in self.get_running_servers():
            tools_by_server[server.name] = server.list_tools()

        return tools_by_server

    def find_tool(self, tool_name: str) -> Optional[tuple[MCPServer, str]]:
        """
        Find which server provides a specific tool.

        Args:
            tool_name: Name of tool to find

        Returns:
            Tuple of (server, tool_name) if found, None otherwise
        """
        server_name = self._tool_index.get(tool_name)

        if not server_name:
            return None

        server = self.servers.get(server_name)
        return (server, tool_name) if server else None

    async def execute_tool(self, tool_name: str, **kwargs) -> Dict:
        """
        Execute a tool by name, automatically routing to correct server.

        Args:
            tool_name: Name of tool to execute
            **kwargs: Tool parameters

        Returns:
            Tool execution result
        """
        result = self.find_tool(tool_name)

        if not result:
            return {
                "success": False,
                "error": f"Tool '{tool_name}' not found in any registered server",
            }

        server, _ = result
        return await server.execute_tool(tool_name, **kwargs)

    def get_tool_schema(self, tool_name: str) -> Optional[Dict]:
        """
        Get schema for a specific tool.

        Args:
            tool_name: Name of tool

        Returns:
            Tool schema if found, None otherwise
        """
        result = self.find_tool(tool_name)

        if not result:
            return None

        server, _ = result
        tool = server.get_tool(tool_name)
        return tool.to_schema() if tool else None

    def get_statistics(self) -> Dict:
        """
        Get registry statistics.

        Returns:
            Dictionary with registry stats
        """
        total_servers = len(self.servers)
        running_servers = len(self.get_running_servers())
        total_tools = len(self._tool_index)

        servers_by_type = {}
        for server in self.servers.values():
            type_name = server.server_type.value
            servers_by_type[type_name] = servers_by_type.get(type_name, 0) + 1

        return {
            "total_servers": total_servers,
            "running_servers": running_servers,
            "total_tools": total_tools,
            "servers_by_type": servers_by_type,
        }

    def _rebuild_tool_index(self):
        """Rebuild the tool name -> server name index."""
        self._tool_index.clear()

        for server in self.get_running_servers():
            for tool_name in server.tools.keys():
                if tool_name in self._tool_index:
                    # Tool name conflict - log warning
                    existing_server = self._tool_index[tool_name]
                    print(
                        f"⚠️  Tool name conflict: '{tool_name}' exists in both "
                        f"'{existing_server}' and '{server.name}'"
                    )
                else:
                    self._tool_index[tool_name] = server.name


# Global registry instance
_registry = MCPRegistry()


def get_mcp_registry() -> MCPRegistry:
    """
    Get the global MCP registry instance.

    Returns:
        Global MCP registry
    """
    return _registry
