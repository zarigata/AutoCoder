"""
FastAPI main application entry point.
Configures routes, middleware, and application lifecycle.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.storage.database import close_db, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events - startup and shutdown."""
    # Startup
    print("🚀 Starting AutoCoder backend...")
    await init_db()
    print("✅ Database initialized")

    # Initialize MCP framework
    from app.mcp.registry import get_mcp_registry
    from app.mcp.servers import (
        chrome_analyzer,
        get_api_tester_mcp,
        get_code_analyzer_mcp,
        get_database_manager_mcp,
        get_filesystem_mcp,
        get_package_manager_mcp,
        get_terminal_mcp,
    )

    mcp_registry = get_mcp_registry()
    try:
        # Register all MCP servers
        await mcp_registry.register_server(chrome_analyzer, auto_start=True)
        await mcp_registry.register_server(get_database_manager_mcp(), auto_start=True)
        await mcp_registry.register_server(get_api_tester_mcp(), auto_start=True)
        await mcp_registry.register_server(get_code_analyzer_mcp(), auto_start=True)
        await mcp_registry.register_server(get_package_manager_mcp(), auto_start=True)
        await mcp_registry.register_server(get_filesystem_mcp(), auto_start=True)
        await mcp_registry.register_server(get_terminal_mcp(), auto_start=True)
        print("✅ MCP servers initialized (7 servers)")
    except Exception as e:
        print(f"⚠️  Warning: MCP initialization failed: {e}")

    # Future: Initialize process manager, etc.
    # await process_manager.start()

    yield

    # Shutdown
    print("🛑 Shutting down AutoCoder backend...")

    # Shutdown MCP servers
    try:
        await mcp_registry.stop_all()
        print("✅ MCP servers stopped")
    except Exception as e:
        print(f"⚠️  Warning: MCP shutdown failed: {e}")

    await close_db()
    print("✅ Database closed")

    # Future: Graceful shutdown of running executions
    # await process_manager.graceful_shutdown_all()


# Create FastAPI application
app = FastAPI(
    title="AutoCoder API",
    description="Autonomous Code Agent System with Multi-LLM Orchestration",
    version="0.1.0",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Root endpoint
@app.get("/")
async def root():
    """API root endpoint."""
    return {
        "name": "AutoCoder API",
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "database": "connected",
    }


# Include routers
from app.api.v1 import projects, llm, mcp, git, research
from app.api import websocket

app.include_router(projects.router, prefix="/api/v1")
app.include_router(llm.router, prefix="/api/v1")
app.include_router(mcp.router, prefix="/api/v1")
app.include_router(git.router, prefix="/api/v1")
app.include_router(research.router, prefix="/api/v1")
app.include_router(websocket.router)

# Additional routers will be added in later phases:
# from app.api.v1 import tasks, execution
# app.include_router(tasks.router, prefix="/api/v1")
# app.include_router(execution.router, prefix="/api/v1")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_reload,
        log_level=settings.log_level.lower(),
    )
