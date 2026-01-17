#!/usr/bin/env python3
"""
Simple local server to run AutoCoder without Docker
"""
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

try:
    import uvicorn
    from fastapi import FastAPI
    from fastapi.staticfiles import StaticFiles
    from fastapi.responses import FileResponse
    from fastapi.middleware.cors import CORSMiddleware
    print("✓ FastAPI and dependencies available")
except ImportError as e:
    print(f"✗ Missing dependency: {e}")
    print("\nPlease install required packages:")
    print("pip install fastapi uvicorn httpx pydantic")
    sys.exit(1)

# Create workspace directory
workspace = Path("workspace/projects")
workspace.mkdir(parents=True, exist_ok=True)
print(f"✓ Workspace created at: {workspace.absolute()}")

# Import the demo backend
sys.path.insert(0, str(Path(__file__).parent / "frontend"))
from demo_backend import app

# Mount static files
frontend_dir = Path(__file__).parent / "frontend"
app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

@app.get("/")
async def root():
    return FileResponse(str(frontend_dir / "enhanced_app.html"))

@app.get("/enhanced_app.html")
async def enhanced_app():
    return FileResponse(str(frontend_dir / "enhanced_app.html"))

if __name__ == "__main__":
    print("\n" + "="*50)
    print("AutoCoder V2.0 - Local Server")
    print("="*50)
    print("\n🚀 Starting server...")
    print("📂 Frontend: http://localhost:8000")
    print("📚 API Docs: http://localhost:8000/docs")
    print("\n⚠️  Make sure Ollama is running:")
    print("   ollama serve")
    print("\n" + "="*50 + "\n")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
