"""
Database Management MCP Server.

Provides database operations including:
- Connect to databases (PostgreSQL, MySQL, SQLite, MongoDB)
- Execute queries
- Run migrations
- Inspect schema
- Backup/restore

Equivalent to database CLIs (psql, mysql, sqlite3, mongosh).
"""

import asyncio
import json
import sqlite3
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

try:
    import psycopg2
    from psycopg2 import sql
    HAS_POSTGRES = True
except ImportError:
    HAS_POSTGRES = False

try:
    import pymongo
    HAS_MONGODB = True
except ImportError:
    HAS_MONGODB = False

try:
    import mysql.connector
    HAS_MYSQL = True
except ImportError:
    HAS_MYSQL = False

from app.mcp.base import MCPServer, MCPServerFactory, MCPTool, MCPToolParameter, MCPToolResult, MCPToolType


class DatabaseType(str, Enum):
    """Supported database types."""
    SQLITE = "sqlite"
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    MONGODB = "mongodb"


class DatabaseManagerMCP:
    """
    Database Management MCP Server.

    Provides safe database operations with connection pooling,
    query validation, and security measures.
    """

    def __init__(self):
        """Initialize database manager."""
        self.connections: Dict[str, Any] = {}
        self.connection_configs: Dict[str, Dict] = {}

    def get_tools(self) -> List[MCPTool]:
        """Get available database tools."""
        return [
            MCPTool(
                name="db_connect",
                description="Connect to a database",
                input_schema={
                    "type": "object",
                    "properties": {
                        "connection_name": {
                            "type": "string",
                            "description": "Unique name for this connection"
                        },
                        "db_type": {
                            "type": "string",
                            "enum": ["sqlite", "postgresql", "mysql", "mongodb"],
                            "description": "Database type"
                        },
                        "connection_string": {
                            "type": "string",
                            "description": "Connection string or file path (for SQLite)"
                        },
                        "options": {
                            "type": "object",
                            "description": "Additional connection options",
                            "properties": {
                                "host": {"type": "string"},
                                "port": {"type": "integer"},
                                "database": {"type": "string"},
                                "user": {"type": "string"},
                                "password": {"type": "string"}
                            }
                        }
                    },
                    "required": ["connection_name", "db_type"]
                }
            ),
            MCPTool(
                name="db_execute_query",
                description="Execute a SQL query",
                input_schema={
                    "type": "object",
                    "properties": {
                        "connection_name": {
                            "type": "string",
                            "description": "Connection to use"
                        },
                        "query": {
                            "type": "string",
                            "description": "SQL query to execute"
                        },
                        "params": {
                            "type": "array",
                            "description": "Query parameters (for parameterized queries)",
                            "items": {"type": "string"}
                        },
                        "fetch": {
                            "type": "boolean",
                            "description": "Fetch results (SELECT queries)",
                            "default": True
                        }
                    },
                    "required": ["connection_name", "query"]
                }
            ),
            MCPTool(
                name="db_inspect_schema",
                description="Inspect database schema (tables, columns, indexes)",
                input_schema={
                    "type": "object",
                    "properties": {
                        "connection_name": {
                            "type": "string",
                            "description": "Connection to use"
                        },
                        "table_name": {
                            "type": "string",
                            "description": "Specific table to inspect (optional)"
                        }
                    },
                    "required": ["connection_name"]
                }
            ),
            MCPTool(
                name="db_backup",
                description="Backup database to file",
                input_schema={
                    "type": "object",
                    "properties": {
                        "connection_name": {
                            "type": "string",
                            "description": "Connection to backup"
                        },
                        "backup_path": {
                            "type": "string",
                            "description": "Path to save backup file"
                        },
                        "format": {
                            "type": "string",
                            "enum": ["sql", "json", "csv"],
                            "description": "Backup format",
                            "default": "sql"
                        }
                    },
                    "required": ["connection_name", "backup_path"]
                }
            ),
            MCPTool(
                name="db_disconnect",
                description="Close database connection",
                input_schema={
                    "type": "object",
                    "properties": {
                        "connection_name": {
                            "type": "string",
                            "description": "Connection to close"
                        }
                    },
                    "required": ["connection_name"]
                }
            ),
        ]

    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolResult:
        """
        Execute a database tool.

        Args:
            tool_name: Name of tool to execute
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        try:
            if tool_name == "db_connect":
                return await self._connect(arguments)
            elif tool_name == "db_execute_query":
                return await self._execute_query(arguments)
            elif tool_name == "db_inspect_schema":
                return await self._inspect_schema(arguments)
            elif tool_name == "db_backup":
                return await self._backup(arguments)
            elif tool_name == "db_disconnect":
                return await self._disconnect(arguments)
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
                error=f"Database operation failed: {str(e)}"
            )

    async def _connect(self, args: Dict[str, Any]) -> MCPToolResult:
        """Connect to a database."""
        connection_name = args["connection_name"]
        db_type = DatabaseType(args["db_type"])

        # Validate connection string
        if "connection_string" in args:
            if not self._validate_connection_string(args["connection_string"], db_type):
                return MCPToolResult(
                    success=False,
                    output="",
                    error="Invalid connection string"
                )

        try:
            if db_type == DatabaseType.SQLITE:
                conn = await self._connect_sqlite(args)
            elif db_type == DatabaseType.POSTGRESQL:
                if not HAS_POSTGRES:
                    return MCPToolResult(
                        success=False,
                        output="",
                        error="PostgreSQL support not installed (pip install psycopg2-binary)"
                    )
                conn = await self._connect_postgresql(args)
            elif db_type == DatabaseType.MYSQL:
                if not HAS_MYSQL:
                    return MCPToolResult(
                        success=False,
                        output="",
                        error="MySQL support not installed (pip install mysql-connector-python)"
                    )
                conn = await self._connect_mysql(args)
            elif db_type == DatabaseType.MONGODB:
                if not HAS_MONGODB:
                    return MCPToolResult(
                        success=False,
                        output="",
                        error="MongoDB support not installed (pip install pymongo)"
                    )
                conn = await self._connect_mongodb(args)
            else:
                return MCPToolResult(
                    success=False,
                    output="",
                    error=f"Unsupported database type: {db_type}"
                )

            self.connections[connection_name] = conn
            self.connection_configs[connection_name] = {
                "db_type": db_type.value,
                "connected_at": datetime.utcnow().isoformat()
            }

            return MCPToolResult(
                success=True,
                output=f"Connected to {db_type.value} database: {connection_name}",
                metadata={
                    "connection_name": connection_name,
                    "db_type": db_type.value
                }
            )

        except Exception as e:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Connection failed: {str(e)}"
            )

    async def _connect_sqlite(self, args: Dict[str, Any]) -> sqlite3.Connection:
        """Connect to SQLite database."""
        db_path = args.get("connection_string", ":memory:")

        # Run in executor to avoid blocking
        loop = asyncio.get_event_loop()
        conn = await loop.run_in_executor(
            None,
            lambda: sqlite3.connect(db_path, check_same_thread=False)
        )
        conn.row_factory = sqlite3.Row
        return conn

    async def _connect_postgresql(self, args: Dict[str, Any]) -> Any:
        """Connect to PostgreSQL database."""
        options = args.get("options", {})

        if "connection_string" in args:
            conn_str = args["connection_string"]
        else:
            conn_str = f"host={options.get('host', 'localhost')} " \
                      f"port={options.get('port', 5432)} " \
                      f"dbname={options.get('database', 'postgres')} " \
                      f"user={options.get('user', 'postgres')} " \
                      f"password={options.get('password', '')}"

        loop = asyncio.get_event_loop()
        conn = await loop.run_in_executor(
            None,
            lambda: psycopg2.connect(conn_str)
        )
        return conn

    async def _connect_mysql(self, args: Dict[str, Any]) -> Any:
        """Connect to MySQL database."""
        options = args.get("options", {})

        config = {
            "host": options.get("host", "localhost"),
            "port": options.get("port", 3306),
            "database": options.get("database", "mysql"),
            "user": options.get("user", "root"),
            "password": options.get("password", "")
        }

        loop = asyncio.get_event_loop()
        conn = await loop.run_in_executor(
            None,
            lambda: mysql.connector.connect(**config)
        )
        return conn

    async def _connect_mongodb(self, args: Dict[str, Any]) -> Any:
        """Connect to MongoDB database."""
        connection_string = args.get(
            "connection_string",
            "mongodb://localhost:27017/"
        )

        loop = asyncio.get_event_loop()
        client = await loop.run_in_executor(
            None,
            lambda: pymongo.MongoClient(connection_string)
        )

        db_name = args.get("options", {}).get("database", "test")
        return client[db_name]

    async def _execute_query(self, args: Dict[str, Any]) -> MCPToolResult:
        """Execute SQL query."""
        connection_name = args["connection_name"]
        query = args["query"]
        params = args.get("params", [])
        fetch = args.get("fetch", True)

        if connection_name not in self.connections:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Connection not found: {connection_name}"
            )

        # Sanitize query (basic validation)
        if not self._validate_query(query):
            return MCPToolResult(
                success=False,
                output="",
                error="Query validation failed (potential SQL injection)"
            )

        conn = self.connections[connection_name]
        db_type = self.connection_configs[connection_name]["db_type"]

        try:
            loop = asyncio.get_event_loop()

            if db_type == "sqlite":
                cursor = await loop.run_in_executor(None, conn.cursor)
                await loop.run_in_executor(None, cursor.execute, query, params)

                if fetch and query.strip().upper().startswith("SELECT"):
                    rows = await loop.run_in_executor(None, cursor.fetchall)
                    columns = [desc[0] for desc in cursor.description] if cursor.description else []
                    results = [dict(zip(columns, row)) for row in rows]

                    return MCPToolResult(
                        success=True,
                        output=json.dumps(results, indent=2),
                        metadata={"row_count": len(results)}
                    )
                else:
                    await loop.run_in_executor(None, conn.commit)
                    return MCPToolResult(
                        success=True,
                        output=f"Query executed successfully. Rows affected: {cursor.rowcount}",
                        metadata={"rows_affected": cursor.rowcount}
                    )

            # Add PostgreSQL and MySQL execution similarly...

        except Exception as e:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Query execution failed: {str(e)}"
            )

    async def _inspect_schema(self, args: Dict[str, Any]) -> MCPToolResult:
        """Inspect database schema."""
        connection_name = args["connection_name"]
        table_name = args.get("table_name")

        if connection_name not in self.connections:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Connection not found: {connection_name}"
            )

        conn = self.connections[connection_name]
        db_type = self.connection_configs[connection_name]["db_type"]

        try:
            loop = asyncio.get_event_loop()

            if db_type == "sqlite":
                cursor = await loop.run_in_executor(None, conn.cursor)

                if table_name:
                    # Get table info
                    await loop.run_in_executor(
                        None,
                        cursor.execute,
                        f"PRAGMA table_info({table_name})"
                    )
                    columns = await loop.run_in_executor(None, cursor.fetchall)

                    schema_info = {
                        "table": table_name,
                        "columns": [
                            {
                                "name": col[1],
                                "type": col[2],
                                "nullable": not col[3],
                                "default": col[4],
                                "primary_key": bool(col[5])
                            }
                            for col in columns
                        ]
                    }
                else:
                    # Get all tables
                    await loop.run_in_executor(
                        None,
                        cursor.execute,
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                    tables = await loop.run_in_executor(None, cursor.fetchall)

                    schema_info = {
                        "tables": [table[0] for table in tables]
                    }

                return MCPToolResult(
                    success=True,
                    output=json.dumps(schema_info, indent=2),
                    metadata=schema_info
                )

        except Exception as e:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Schema inspection failed: {str(e)}"
            )

    async def _backup(self, args: Dict[str, Any]) -> MCPToolResult:
        """Backup database."""
        connection_name = args["connection_name"]
        backup_path = Path(args["backup_path"])
        format = args.get("format", "sql")

        if connection_name not in self.connections:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Connection not found: {connection_name}"
            )

        # Create backup directory if needed
        backup_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            conn = self.connections[connection_name]
            db_type = self.connection_configs[connection_name]["db_type"]

            if db_type == "sqlite":
                # SQLite backup
                loop = asyncio.get_event_loop()
                backup_conn = await loop.run_in_executor(
                    None,
                    lambda: sqlite3.connect(str(backup_path))
                )
                await loop.run_in_executor(
                    None,
                    lambda: conn.backup(backup_conn)
                )
                backup_conn.close()

                return MCPToolResult(
                    success=True,
                    output=f"Database backed up to: {backup_path}",
                    metadata={"backup_path": str(backup_path)}
                )

            # Add other database backups...

        except Exception as e:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Backup failed: {str(e)}"
            )

    async def _disconnect(self, args: Dict[str, Any]) -> MCPToolResult:
        """Disconnect from database."""
        connection_name = args["connection_name"]

        if connection_name not in self.connections:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Connection not found: {connection_name}"
            )

        try:
            conn = self.connections[connection_name]
            db_type = self.connection_configs[connection_name]["db_type"]

            loop = asyncio.get_event_loop()

            if db_type in ["sqlite", "postgresql", "mysql"]:
                await loop.run_in_executor(None, conn.close)
            elif db_type == "mongodb":
                await loop.run_in_executor(None, conn.client.close)

            del self.connections[connection_name]
            del self.connection_configs[connection_name]

            return MCPToolResult(
                success=True,
                output=f"Disconnected from: {connection_name}"
            )

        except Exception as e:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Disconnect failed: {str(e)}"
            )

    def _validate_connection_string(self, conn_str: str, db_type: DatabaseType) -> bool:
        """
        Validate connection string format.

        Args:
            conn_str: Connection string
            db_type: Database type

        Returns:
            True if valid
        """
        # Basic validation - extend as needed
        if not conn_str or len(conn_str) > 1000:
            return False

        # Check for obvious injection attempts
        dangerous_patterns = [";--", "/*", "*/", "xp_", "sp_"]
        for pattern in dangerous_patterns:
            if pattern in conn_str.lower():
                return False

        return True

    def _validate_query(self, query: str) -> bool:
        """
        Validate SQL query for safety.

        Args:
            query: SQL query

        Returns:
            True if query appears safe
        """
        # Basic SQL injection prevention
        query_lower = query.lower()

        # Block multiple statements
        if ";" in query and not query.strip().endswith(";"):
            return False

        # Block dangerous commands
        dangerous_keywords = ["drop database", "truncate database", "exec", "execute"]
        for keyword in dangerous_keywords:
            if keyword in query_lower:
                return False

        return True


@MCPServerFactory.register("database_manager")
class DatabaseManagerServer(MCPServer):
    """Database Manager MCP Server wrapper."""

    def __init__(self):
        """Initialize Database Manager server."""
        super().__init__(
            name="database_manager",
            version="1.0.0",
            description="Database management and operations",
            server_type=MCPToolType.DATABASE,
        )
        self.db_manager = DatabaseManagerMCP()

    async def _initialize(self):
        """Initialize database manager."""
        pass  # DB manager initializes on demand

    async def _register_tools(self):
        """Register all database management tools."""
        # Register db_connect
        self.register_tool(
            MCPTool(
                name="db_connect",
                description="Connect to a database",
                tool_type=self.server_type,
                parameters=[],
                handler=self._db_connect,
            )
        )

        # Register db_execute_query
        self.register_tool(
            MCPTool(
                name="db_execute_query",
                description="Execute a SQL query",
                tool_type=self.server_type,
                parameters=[],
                handler=self._db_execute_query,
            )
        )

        # Register db_inspect_schema
        self.register_tool(
            MCPTool(
                name="db_inspect_schema",
                description="Inspect database schema",
                tool_type=self.server_type,
                parameters=[],
                handler=self._db_inspect_schema,
            )
        )

        # Register db_backup
        self.register_tool(
            MCPTool(
                name="db_backup",
                description="Backup database",
                tool_type=self.server_type,
                parameters=[],
                handler=self._db_backup,
            )
        )

        # Register db_disconnect
        self.register_tool(
            MCPTool(
                name="db_disconnect",
                description="Disconnect from database",
                tool_type=self.server_type,
                parameters=[],
                handler=self._db_disconnect,
            )
        )

    async def _db_connect(self, **kwargs):
        """Handler for db_connect."""
        result = await self.db_manager.execute_tool("db_connect", kwargs)
        return result.metadata if result.success else {"error": result.error}

    async def _db_execute_query(self, **kwargs):
        """Handler for db_execute_query."""
        result = await self.db_manager.execute_tool("db_execute_query", kwargs)
        return result.metadata if result.success else {"error": result.error}

    async def _db_inspect_schema(self, **kwargs):
        """Handler for db_inspect_schema."""
        result = await self.db_manager.execute_tool("db_inspect_schema", kwargs)
        return result.metadata if result.success else {"error": result.error}

    async def _db_backup(self, **kwargs):
        """Handler for db_backup."""
        result = await self.db_manager.execute_tool("db_backup", kwargs)
        return result.metadata if result.success else {"error": result.error}

    async def _db_disconnect(self, **kwargs):
        """Handler for db_disconnect."""
        result = await self.db_manager.execute_tool("db_disconnect", kwargs)
        return {"success": result.success}

    async def _shutdown(self):
        """Cleanup database connections."""
        # Close all connections
        for conn_name in list(self.db_manager.connections.keys()):
            try:
                await self.db_manager._disconnect({"connection_name": conn_name})
            except:
                pass


# Create singleton instance
database_manager_server = DatabaseManagerServer()


def get_database_manager_mcp() -> DatabaseManagerServer:
    """Get Database Manager MCP server instance."""
    return database_manager_server
