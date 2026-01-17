#!/usr/bin/env python3
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import uvicorn

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return FileResponse("index.html")

@app.get("/health")
async def health():
    return {"status": "healthy", "version": "2.0"}

@app.get("/styles.css")
async def styles():
    return FileResponse("styles.css")

@app.get("/app.js")
async def appjs():
    return FileResponse("app.js")

if __name__ == "__main__":
    print("Starting test server on http://localhost:5123")
    uvicorn.run(app, host="0.0.0.0", port=5123)
