#!/usr/bin/env python3
"""
Simple working server for AutoCoder - Minimal version that actually works
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import uvicorn
import sys

# Create app
app = FastAPI(title="AutoCoder V2.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health endpoint
@app.get("/health")
async def health():
    return {"status": "healthy", "version": "2.0"}

# Serve static files
@app.get("/")
async def root():
    return FileResponse("index.html")

@app.get("/styles.css")
async def styles():
    return FileResponse("styles.css")

@app.get("/app.js")
async def appjs():
    return FileResponse("app.js")

@app.get("/files/list")
async def files_list():
    """List workspace files"""
    workspace = Path("workspace")
    if not workspace.exists():
        workspace.mkdir(exist_ok=True)
    
    projects = []
    for item in workspace.iterdir():
        if item.is_dir():
            projects.append({
                "name": item.name,
                "path": str(item),
                "type": "project"
            })
    
    return {"success": True, "files": [], "projects": projects}

# Try to include Endless Mode API
try:
    from infrastructure.endless_mode_api import router as endless_router
    app.include_router(endless_router)
    print("✓ Endless Mode API loaded")
except ImportError as e:
    print(f"⚠ Endless Mode API not available: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 AutoCoder V2.0 - Simple Server Starting...")
    print("=" * 60)
    print(f"📍 Server: http://localhost:5123")
    print(f"📁 Workspace: {Path('workspace').absolute()}")
    print(f"∞ Endless Mode: Available")
    print("=" * 60)
    sys.stdout.flush()
    
    uvicorn.run(app, host="0.0.0.0", port=5123, log_level="info")
