from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import structlog
import asyncio

from autocoder import __version__
from autocoder.core.config import settings
from autocoder.llm.orchestrator import LLMOrchestrator, TaskComplexity
from autocoder.llm.base import Message
from autocoder.llm.session_manager import SessionManager
from autocoder.llm.google_cloud import VertexAIProvider, CodeyProvider, CloudCodeIntegration
from autocoder.agents.orchestrator import AgentOrchestrator
from autocoder.agents.file_manager import FileManagerAgent
from autocoder.rag.engine import RAGEngine
from autocoder.core.project_manager import ProjectManager
from autocoder.server.session_routes import router as session_router
from autocoder.server.google_cloud_routes import router as google_cloud_router
from autocoder.server.project_routes import router as project_router

logger = structlog.get_logger()

app = FastAPI(
    title="AutoCoder API",
    description="Autonomous coding system using small LLMs augmented with agents, MCPs, and RAG",
    version=__version__
)

# Register routers
app.include_router(session_router)
app.include_router(google_cloud_router)
app.include_router(project_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

llm_orchestrator: Optional[LLMOrchestrator] = None
agent_orchestrator: Optional[AgentOrchestrator] = None
rag_engine: Optional[RAGEngine] = None
session_manager: Optional[SessionManager] = None
project_manager: Optional[ProjectManager] = None
file_manager_agent: Optional[FileManagerAgent] = None
vertex_ai: Optional[VertexAIProvider] = None
codey: Optional[CodeyProvider] = None
cloud_code: Optional[CloudCodeIntegration] = None


@app.on_event("startup")
async def startup_event():
    global llm_orchestrator, agent_orchestrator, rag_engine, session_manager, project_manager, file_manager_agent, vertex_ai, codey, cloud_code
    
    logger.info("Starting AutoCoder server", version=__version__)
    
    llm_orchestrator = LLMOrchestrator()
    agent_orchestrator = AgentOrchestrator(llm_orchestrator)
    session_manager = SessionManager(llm_orchestrator, max_parallel_sessions=10)
    
    # Initialize project manager
    project_manager = ProjectManager(base_workspace=settings.workspace_root)
    file_manager_agent = FileManagerAgent(llm_orchestrator, project_manager)
    agent_orchestrator.add_custom_agent("file_manager", file_manager_agent)
    
    # Initialize Google Cloud integrations
    try:
        vertex_ai = VertexAIProvider()
        await vertex_ai.initialize()
        logger.info("Vertex AI initialized")
    except Exception as e:
        logger.warning(f"Vertex AI initialization failed: {e}")
    
    try:
        codey = CodeyProvider()
        await codey.initialize()
        logger.info("Codey initialized")
    except Exception as e:
        logger.warning(f"Codey initialization failed: {e}")
    
    cloud_code = CloudCodeIntegration()
    
    if settings.rag_enabled:
        rag_engine = RAGEngine()
        await rag_engine.initialize()
    
    logger.info("AutoCoder server started successfully")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down AutoCoder server")


@app.get("/")
async def root():
    return {
        "name": "AutoCoder API",
        "version": __version__,
        "status": "running"
    }


@app.get("/health")
async def health_check():
    health_status = await llm_orchestrator.health_check()
    
    return {
        "status": "healthy",
        "llm_providers": health_status,
        "rag_enabled": settings.rag_enabled
    }


class GenerateRequest(BaseModel):
    messages: List[Dict[str, str]]
    provider: Optional[str] = None
    model: Optional[str] = None
    temperature: float = 0.7
    max_tokens: Optional[int] = None
    stream: bool = False


@app.post("/api/generate")
async def generate(request: GenerateRequest):
    messages = [Message(**msg) for msg in request.messages]
    
    if request.stream:
        async def generate_stream():
            async for chunk in llm_orchestrator.generate_stream(
                messages=messages,
                provider=request.provider,
                model=request.model,
                temperature=request.temperature,
                max_tokens=request.max_tokens
            ):
                yield f"data: {chunk}\n\n"
        
        return StreamingResponse(generate_stream(), media_type="text/event-stream")
    else:
        response = await llm_orchestrator.generate(
            messages=messages,
            provider=request.provider,
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens
        )
        
        return {
            "content": response.content,
            "model": response.model,
            "provider": response.provider,
            "tokens_used": response.tokens_used,
            "cost": response.cost,
            "latency_ms": response.latency_ms
        }


class TaskRequest(BaseModel):
    description: str
    context: Optional[Dict[str, Any]] = None
    auto_plan: bool = True


@app.post("/api/tasks")
async def create_task(request: TaskRequest):
    result = await agent_orchestrator.execute_task(
        description=request.description,
        context=request.context,
        auto_plan=request.auto_plan
    )
    
    return result


@app.get("/api/tasks/status")
async def get_task_status():
    status = await agent_orchestrator.get_agent_status()
    return status


class IndexRequest(BaseModel):
    urls: Optional[List[str]] = None
    files: Optional[List[str]] = None


@app.post("/api/rag/index")
async def index_documents(request: IndexRequest):
    if not rag_engine:
        raise HTTPException(status_code=400, detail="RAG is not enabled")
    
    total_chunks = 0
    
    if request.urls:
        total_chunks += await rag_engine.index_from_urls(request.urls)
    
    if request.files:
        total_chunks += await rag_engine.index_from_files(request.files)
    
    return {
        "status": "success",
        "chunks_indexed": total_chunks
    }


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5


@app.post("/api/rag/search")
async def search_documents(request: SearchRequest):
    if not rag_engine:
        raise HTTPException(status_code=400, detail="RAG is not enabled")
    
    results = await rag_engine.search(request.query, top_k=request.top_k)
    
    return {
        "results": results,
        "count": len(results)
    }


@app.get("/api/rag/stats")
async def get_rag_stats():
    if not rag_engine:
        raise HTTPException(status_code=400, detail="RAG is not enabled")
    
    stats = await rag_engine.get_stats()
    return stats


@app.get("/api/models")
async def get_available_models():
    models = await llm_orchestrator.get_available_models()
    return {"models": models}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    
    try:
        while True:
            data = await websocket.receive_json()
            
            if data.get("type") == "generate":
                messages = [Message(**msg) for msg in data.get("messages", [])]
                
                async for chunk in llm_orchestrator.generate_stream(
                    messages=messages,
                    temperature=data.get("temperature", 0.7)
                ):
                    await websocket.send_json({
                        "type": "chunk",
                        "content": chunk
                    })
                
                await websocket.send_json({"type": "done"})
            
            elif data.get("type") == "task":
                result = await agent_orchestrator.execute_task(
                    description=data.get("description"),
                    context=data.get("context"),
                    auto_plan=data.get("auto_plan", True)
                )
                
                await websocket.send_json({
                    "type": "task_result",
                    "result": result
                })
    
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close()


def main():
    import uvicorn
    
    uvicorn.run(
        "autocoder.server.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )


if __name__ == "__main__":
    main()
