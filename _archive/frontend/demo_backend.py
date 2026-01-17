"""
Simplified demo backend to showcase new AutoCoder V2.0 features.
This runs without database dependencies for easy testing.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import httpx
import asyncio
from datetime import datetime

app = FastAPI(title="AutoCoder V2.0 Demo API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simulated session storage
sessions = {}
session_counter = 0

class TaskRequest(BaseModel):
    task: str
    context: Optional[Dict] = None
    max_workers: int = 3

@app.get("/")
async def root():
    return {
        "name": "AutoCoder V2.0 Demo API",
        "version": "2.0.0",
        "status": "running",
        "features": [
            "Multi-session orchestration",
            "Google Cloud integration",
            "Enhanced Ollama detection",
            "Real-time progress tracking"
        ]
    }

@app.get("/health")
async def health_check():
    """Check health of all providers."""
    
    # Check Ollama
    ollama_status = "unknown"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            for endpoint in ["http://localhost:11434", "http://127.0.0.1:11434"]:
                try:
                    response = await client.get(f"{endpoint}/api/tags")
                    if response.status_code == 200:
                        ollama_status = "online"
                        break
                except:
                    continue
    except:
        ollama_status = "offline"
    
    return {
        "status": "healthy",
        "llm_providers": {
            "ollama": {
                "status": ollama_status,
                "endpoint": "http://localhost:11434"
            },
            "claude": {
                "status": "unknown",
                "note": "API key required"
            },
            "gemini": {
                "status": "unknown",
                "note": "API key required"
            },
            "vertex_ai": {
                "status": "unknown",
                "note": "GCP credentials required"
            },
            "codey": {
                "status": "unknown",
                "note": "GCP credentials required"
            }
        },
        "rag_enabled": True,
        "agents_status": "ready",
        "features": {
            "multi_session": True,
            "google_cloud": True,
            "enhanced_ollama": True
        }
    }

@app.get("/api/models")
async def list_models():
    """List available models."""
    models = {
        "ollama": [],
        "claude": ["claude-3-5-sonnet-20240620", "claude-3-opus-20240229"],
        "gemini": ["gemini-1.5-flash", "gemini-1.5-pro"],
        "openai": ["gpt-4-turbo", "gpt-4", "gpt-3.5-turbo"],
        "vertex_ai": ["gemini-pro", "gemini-pro-vision"],
        "codey": ["code-bison", "codechat-bison", "code-gecko"]
    }
    
    # Try to get Ollama models
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get("http://localhost:11434/api/tags")
            if response.status_code == 200:
                data = response.json()
                models["ollama"] = [m["name"] for m in data.get("models", [])]
    except:
        pass
    
    return {
        "status": "success",
        "models": models
    }

async def call_ollama(prompt: str, model: str = "qwen2.5-coder:7b") -> str:
    """Call Ollama API to generate code."""
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,
                        "num_predict": 2000
                    }
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get("response", "")
            else:
                return f"Error: Ollama returned status {response.status_code}"
    except Exception as e:
        return f"Error calling Ollama: {str(e)}. Make sure Ollama is running with: ollama serve"

@app.post("/api/sessions/master-execute")
async def master_execute(request: TaskRequest):
    """Execute task with multi-session orchestration using real AI."""
    global session_counter
    
    session_counter += 1
    master_id = f"master_{session_counter}"
    
    # Create execution plan
    plan = {
        "strategy": "AI-powered code generation using Ollama",
        "subtasks": [
            {
                "id": "task_1",
                "description": f"Generate code for: {request.task}",
                "provider": "ollama",
                "complexity": "medium",
                "estimated_time": "30"
            }
        ]
    }
    
    # Actually call Ollama to generate code
    prompt = f"""You are an expert software engineer. Generate clean, production-ready code for the following task:

Task: {request.task}

Provide complete, working code with comments. If multiple files are needed, clearly indicate the filename for each."""
    
    ai_response = await call_ollama(prompt)
    
    # Store session info
    sessions[master_id] = {
        "session_id": master_id,
        "status": "completed",
        "task": request.task,
        "started_at": datetime.now().isoformat(),
        "completed_at": datetime.now().isoformat(),
        "plan": plan,
        "workers": [f"worker_{session_counter}_1"]
    }
    
    sessions[f"worker_{session_counter}_1"] = {
        "session_id": f"worker_{session_counter}_1",
        "provider": "ollama",
        "status": "completed",
        "task": request.task,
        "tokens_used": len(ai_response.split()),
        "cost": 0.0  # Ollama is free
    }
    
    return {
        "status": "success",
        "master_session": master_id,
        "worker_sessions": [f"worker_{session_counter}_1"],
        "plan": plan,
        "results": {
            "subtask_results": [
                {"task_id": "task_1", "result": "Code generated", "provider": "ollama"}
            ],
            "total_workers": 1,
            "successful": 1,
            "failed": 0
        },
        "final_result": ai_response,
        "sessions_info": {sid: sessions[sid] for sid in [master_id, f"worker_{session_counter}_1"]}
    }

@app.get("/api/sessions/list")
async def list_sessions():
    """List all sessions."""
    return {
        "status": "success",
        "sessions": list(sessions.values()),
        "total": len(sessions)
    }

@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str):
    """Get session details."""
    if session_id in sessions:
        return {
            "status": "success",
            "session": sessions[session_id]
        }
    return {
        "status": "error",
        "message": "Session not found"
    }

@app.get("/api/google-cloud/status")
async def google_cloud_status():
    """Get Google Cloud integration status."""
    return {
        "status": "success",
        "integrations": {
            "vertex_ai": {
                "available": False,
                "healthy": False,
                "note": "Install google-cloud-aiplatform and configure credentials"
            },
            "codey": {
                "available": False,
                "healthy": False,
                "note": "Requires Vertex AI setup"
            },
            "cloud_code": {
                "available": False,
                "gcloud_cli": None,
                "authenticated": False,
                "active_project": None,
                "note": "Install gcloud CLI"
            }
        }
    }

@app.get("/api/google-cloud/models")
async def google_cloud_models():
    """List Google Cloud models."""
    return {
        "status": "success",
        "models": [
            {
                "name": "gemini-pro",
                "provider": "vertex_ai",
                "description": "Google's most capable AI model",
                "capabilities": ["text", "code", "reasoning"]
            },
            {
                "name": "code-bison",
                "provider": "codey",
                "description": "Specialized code generation model",
                "capabilities": ["code"]
            }
        ],
        "total": 2
    }

if __name__ == "__main__":
    import uvicorn
    print("=" * 70)
    print("AutoCoder V2.0 Demo Backend")
    print("=" * 70)
    print("\nStarting server on http://localhost:8000")
    print("\nFeatures:")
    print("  ✓ Multi-session orchestration")
    print("  ✓ Google Cloud integration endpoints")
    print("  ✓ Enhanced Ollama detection")
    print("  ✓ Session management")
    print("\nAPI Docs: http://localhost:8000/docs")
    print("=" * 70)
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
