"""
MCP Base Classes - Model Context Protocol server framework.

Provides base classes for implementing MCP servers that extend
the autonomous code generation system with custom tools and capabilities.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional


class MCPToolType(str, Enum):
    """Types of MCP tools."""

    SYSTEM_MONITOR = "system_monitor"
    BROWSER_CONTROL = "browser_control"
    FILE_SYSTEM = "file_system"
    DATABASE = "database"
    API_CLIENT = "api_client"
    CUSTOM = "custom"


class MCPStatus(str, Enum):
    """MCP server status."""

    INITIALIZING = "initializing"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"
    STOPPED = "stopped"


@dataclass
class MCPToolParameter:
    """Parameter definition for an MCP tool."""

    name: str
    type: str  # string, number, boolean, object, array
    description: str
    required: bool = True
    default: Any = None
    enum: Optional[List[Any]] = None
    properties: Optional[Dict[str, "MCPToolParameter"]] = None  # For object types


@dataclass
class MCPTool:
    """
    Definition of an MCP tool/capability.

    Tools are callable functions that agents can invoke to
    interact with external systems or perform specialized tasks.
    """

    name: str
    description: str
    tool_type: MCPToolType = MCPToolType.CUSTOM
    parameters: Optional[List[MCPToolParameter]] = None
    input_schema: Optional[Dict[str, Any]] = None
    handler: Optional[Callable] = None
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate that either parameters or input_schema is provided."""
        if self.parameters is None and self.input_schema is None:
            self.parameters = []
        if self.input_schema is None and self.parameters is not None:
            # Build input_schema from parameters
            self.input_schema = self._build_schema_from_parameters()

    def _build_schema_from_parameters(self) -> Dict[str, Any]:
        """Build JSON schema from MCPToolParameter list."""
        if not self.parameters:
            return {"type": "object", "properties": {}, "required": []}

        properties = {}
        required = []

        for param in self.parameters:
            param_schema = {
                "type": param.type,
                "description": param.description,
            }

            if param.enum:
                param_schema["enum"] = param.enum

            if param.default is not None:
                param_schema["default"] = param.default

            if param.properties:
                param_schema["properties"] = {
                    name: {
                        "type": p.type,
                        "description": p.description,
                    }
                    for name, p in param.properties.items()
                }

            properties[param.name] = param_schema

            if param.required:
                required.append(param.name)

        return {
            "type": "object",
            "properties": properties,
            "required": required,
        }


    def to_schema(self) -> Dict[str, Any]:
        """
        Convert tool to JSON schema format.

        Returns:
            Tool schema compatible with LLM function calling
        """
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.input_schema or self._build_schema_from_parameters(),
        }

    async def execute(self, **kwargs) -> Dict[str, Any]:
        """
        Execute the tool with given parameters.

        Args:
            **kwargs: Tool parameters

        Returns:
            Tool execution result
        """
        if not self.enabled:
            return {
                "success": False,
                "error": f"Tool '{self.name}' is disabled",
            }

        try:
            result = await self.handler(**kwargs)
            return {
                "success": True,
                "result": result,
                "tool": self.name,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "tool": self.name,
            }


@dataclass
class MCPToolResult:
    """
    Result of an MCP tool execution.

    Standardized result format returned by all MCP tool operations.
    """

    success: bool
    output: str = ""
    error: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MCPServerInfo:
    """Information about an MCP server."""

    name: str
    version: str
    description: str
    server_type: MCPToolType
    status: MCPStatus
    tools: List[str]  # Tool names
    started_at: Optional[datetime] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class MCPServer(ABC):
    """
    Base class for MCP servers.

    An MCP server provides a collection of tools that extend
    the autonomous code generation system with custom capabilities.

    Subclasses must implement:
    - _initialize(): Set up server-specific resources
    - _shutdown(): Clean up resources
    - _register_tools(): Register available tools
    """

    def __init__(
        self,
        name: str,
        version: str = "1.0.0",
        description: str = "",
        server_type: MCPToolType = MCPToolType.CUSTOM,
    ):
        """
        Initialize MCP server.

        Args:
            name: Server name
            version: Server version
            description: Server description
            server_type: Type of server
        """
        self.name = name
        self.version = version
        self.description = description
        self.server_type = server_type
        self.status = MCPStatus.INITIALIZING
        self.tools: Dict[str, MCPTool] = {}
        self.started_at: Optional[datetime] = None
        self.error_message: Optional[str] = None
        self.metadata: Dict[str, Any] = {}

    async def start(self):
        """Start the MCP server."""
        try:
            print(f"🚀 Starting MCP server: {self.name}")

            # Initialize server-specific resources
            await self._initialize()

            # Register tools
            await self._register_tools()

            self.status = MCPStatus.RUNNING
            self.started_at = datetime.utcnow()
            self.error_message = None

            print(f"✅ MCP server '{self.name}' started with {len(self.tools)} tools")

        except Exception as e:
            self.status = MCPStatus.ERROR
            self.error_message = str(e)
            print(f"❌ Error starting MCP server '{self.name}': {e}")
            raise

    async def stop(self):
        """Stop the MCP server."""
        try:
            print(f"🛑 Stopping MCP server: {self.name}")

            await self._shutdown()

            self.status = MCPStatus.STOPPED
            print(f"✅ MCP server '{self.name}' stopped")

        except Exception as e:
            self.status = MCPStatus.ERROR
            self.error_message = str(e)
            print(f"❌ Error stopping MCP server '{self.name}': {e}")
            raise

    def register_tool(self, tool: MCPTool):
        """
        Register a tool with the server.

        Args:
            tool: Tool to register
        """
        self.tools[tool.name] = tool
        print(f"📦 Registered tool: {tool.name} ({tool.tool_type.value})")

    def get_tool(self, name: str) -> Optional[MCPTool]:
        """
        Get a tool by name.

        Args:
            name: Tool name

        Returns:
            Tool if found, None otherwise
        """
        return self.tools.get(name)

    def list_tools(self) -> List[Dict[str, Any]]:
        """
        List all available tools.

        Returns:
            List of tool schemas
        """
        return [tool.to_schema() for tool in self.tools.values() if tool.enabled]

    async def execute_tool(self, tool_name: str, **kwargs) -> Dict[str, Any]:
        """
        Execute a tool by name.

        Args:
            tool_name: Name of tool to execute
            **kwargs: Tool parameters

        Returns:
            Tool execution result
        """
        tool = self.get_tool(tool_name)

        if not tool:
            return {
                "success": False,
                "error": f"Tool '{tool_name}' not found in server '{self.name}'",
            }

        return await tool.execute(**kwargs)

    def get_info(self) -> MCPServerInfo:
        """
        Get server information.

        Returns:
            Server info
        """
        return MCPServerInfo(
            name=self.name,
            version=self.version,
            description=self.description,
            server_type=self.server_type,
            status=self.status,
            tools=list(self.tools.keys()),
            started_at=self.started_at,
            error_message=self.error_message,
            metadata=self.metadata,
        )

    @abstractmethod
    async def _initialize(self):
        """
        Initialize server-specific resources.

        Override this method to set up any resources needed by the server
        (database connections, API clients, system monitors, etc.).
        """
        pass

    @abstractmethod
    async def _shutdown(self):
        """
        Shut down server-specific resources.

        Override this method to clean up resources when the server stops.
        """
        pass

    @abstractmethod
    async def _register_tools(self):
        """
        Register available tools.

        Override this method to register all tools provided by the server.
        Use self.register_tool() to add each tool.
        """
        pass


class MCPServerFactory:
    """Factory for creating MCP servers."""

    _server_classes: Dict[str, type] = {}

    @classmethod
    def register(cls, server_name: str):
        """
        Decorator to register an MCP server class.

        Args:
            server_name: Name to register the server under

        Example:
            @MCPServerFactory.register("chrome_analyzer")
            class ChromeAnalyzerServer(MCPServer):
                ...
        """
        def decorator(server_class: type):
            cls._server_classes[server_name] = server_class
            return server_class
        return decorator

    @classmethod
    def create(cls, server_name: str, **kwargs) -> MCPServer:
        """
        Create an MCP server instance.

        Args:
            server_name: Name of registered server
            **kwargs: Server initialization arguments

        Returns:
            MCP server instance

        Raises:
            ValueError: If server not registered
        """
        if server_name not in cls._server_classes:
            raise ValueError(f"MCP server '{server_name}' not registered")

        server_class = cls._server_classes[server_name]
        return server_class(**kwargs)

    @classmethod
    def list_servers(cls) -> List[str]:
        """
        List all registered server types.

        Returns:
            List of server names
        """
        return list(cls._server_classes.keys())
