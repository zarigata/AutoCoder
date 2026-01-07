"""
API endpoints for MCP (Model Context Protocol) management.

Provides REST API for managing MCP servers, listing tools,
and executing MCP tool calls.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.mcp.client import get_mcp_client
from app.mcp.registry import get_mcp_registry

router = APIRouter(prefix="/mcp", tags=["mcp"])

# Get global MCP instances
mcp_client = get_mcp_client()
mcp_registry = get_mcp_registry()


# Request/Response schemas
class ToolExecuteRequest(BaseModel):
    """Request to execute an MCP tool."""

    tool_name: str
    parameters: Optional[Dict[str, Any]] = None
    server_name: Optional[str] = None


class ToolBatchExecuteRequest(BaseModel):
    """Request to execute multiple tools."""

    tool_calls: List[Dict[str, Any]]


class ServerControlRequest(BaseModel):
    """Request to control an MCP server."""

    action: str  # start, stop, restart


# API Endpoints


@router.get("/servers")
async def list_servers():
    """List all registered MCP servers."""
    servers = await mcp_client.list_servers()
    return {"servers": servers}


@router.get("/servers/{server_name}")
async def get_server(server_name: str):
    """Get details about a specific MCP server."""
    server = mcp_registry.get_server(server_name)

    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MCP server '{server_name}' not found",
        )

    info = server.get_info()
    return {
        "name": info.name,
        "version": info.version,
        "description": info.description,
        "type": info.server_type.value,
        "status": info.status.value,
        "tool_count": len(info.tools),
        "tools": info.tools,
        "started_at": info.started_at.isoformat() if info.started_at else None,
        "error": info.error_message,
        "metadata": info.metadata,
    }


@router.post("/servers/{server_name}/control")
async def control_server(server_name: str, request: ServerControlRequest):
    """Control an MCP server (start, stop, restart)."""
    server = mcp_registry.get_server(server_name)

    if not server:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"MCP server '{server_name}' not found",
        )

    try:
        if request.action == "start":
            await mcp_registry.start_server(server_name)
            return {"message": f"Server '{server_name}' started"}

        elif request.action == "stop":
            await mcp_registry.stop_server(server_name)
            return {"message": f"Server '{server_name}' stopped"}

        elif request.action == "restart":
            await mcp_registry.stop_server(server_name)
            await mcp_registry.start_server(server_name)
            return {"message": f"Server '{server_name}' restarted"}

        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid action '{request.action}'. Must be: start, stop, restart",
            )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error controlling server: {str(e)}",
        )


@router.get("/tools")
async def list_tools(server_name: Optional[str] = None):
    """
    List all available MCP tools.

    Args:
        server_name: Optional server filter
    """
    tools = await mcp_client.list_tools(server_name=server_name)
    return {"tools": tools, "count": len(tools)}


@router.get("/tools/{tool_name}")
async def get_tool_schema(tool_name: str):
    """Get schema for a specific MCP tool."""
    schema = await mcp_client.get_tool_schema(tool_name)

    if not schema:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_name}' not found",
        )

    return schema


@router.post("/tools/{tool_name}/execute")
async def execute_tool(tool_name: str, request: ToolExecuteRequest):
    """Execute a specific MCP tool."""
    result = await mcp_client.execute(
        tool_name=tool_name,
        parameters=request.parameters,
        server_name=request.server_name,
    )

    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result.get("error", "Tool execution failed"),
        )

    return result


@router.post("/tools/execute")
async def execute_tool_direct(request: ToolExecuteRequest):
    """Execute an MCP tool (alternative endpoint)."""
    result = await mcp_client.execute(
        tool_name=request.tool_name,
        parameters=request.parameters,
        server_name=request.server_name,
    )

    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result.get("error", "Tool execution failed"),
        )

    return result


@router.post("/tools/batch-execute")
async def batch_execute_tools(request: ToolBatchExecuteRequest):
    """Execute multiple MCP tools in sequence."""
    results = await mcp_client.execute_batch(request.tool_calls)

    success_count = sum(1 for r in results if r.get("success"))
    failure_count = len(results) - success_count

    return {
        "results": results,
        "total": len(results),
        "success": success_count,
        "failed": failure_count,
    }


@router.get("/health")
async def check_health(server_name: Optional[str] = None):
    """Check health of MCP servers."""
    health = await mcp_client.check_health(server_name=server_name)
    return health


@router.get("/stats")
async def get_statistics():
    """Get MCP system statistics."""
    stats = mcp_client.get_statistics()
    return stats
