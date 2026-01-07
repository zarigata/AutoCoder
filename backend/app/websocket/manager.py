"""
WebSocket connection manager for real-time updates.
Manages WebSocket connections and broadcasts messages to clients.
"""

from typing import Dict, List
from fastapi import WebSocket, WebSocketDisconnect
import json
import asyncio
from datetime import datetime


class ConnectionManager:
    """Manages WebSocket connections for projects."""

    def __init__(self):
        # Map of project_id -> list of WebSocket connections
        self.active_connections: Dict[str, List[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, project_id: str):
        """Accept a new WebSocket connection for a project."""
        await websocket.accept()

        async with self._lock:
            if project_id not in self.active_connections:
                self.active_connections[project_id] = []
            self.active_connections[project_id].append(websocket)

        print(f"✅ WebSocket connected for project {project_id}. Total connections: {len(self.active_connections[project_id])}")

    async def disconnect(self, websocket: WebSocket, project_id: str):
        """Remove a WebSocket connection."""
        async with self._lock:
            if project_id in self.active_connections:
                if websocket in self.active_connections[project_id]:
                    self.active_connections[project_id].remove(websocket)

                # Clean up empty project connection lists
                if not self.active_connections[project_id]:
                    del self.active_connections[project_id]

        print(f"❌ WebSocket disconnected for project {project_id}")

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send a message to a specific WebSocket connection."""
        try:
            await websocket.send_json(message)
        except Exception as e:
            print(f"Error sending message to websocket: {e}")

    async def broadcast(self, project_id: str, message: dict):
        """Broadcast a message to all connections for a project."""
        if project_id not in self.active_connections:
            return

        # Add timestamp if not present
        if "timestamp" not in message:
            message["timestamp"] = datetime.utcnow().isoformat()

        # Send to all active connections
        disconnected = []
        for connection in self.active_connections[project_id]:
            try:
                await connection.send_json(message)
            except WebSocketDisconnect:
                disconnected.append(connection)
            except Exception as e:
                print(f"Error broadcasting to websocket: {e}")
                disconnected.append(connection)

        # Clean up disconnected connections
        if disconnected:
            async with self._lock:
                for connection in disconnected:
                    if connection in self.active_connections[project_id]:
                        self.active_connections[project_id].remove(connection)

    async def broadcast_task_update(self, project_id: str, task_id: str, status: str, progress: float = 0.0):
        """Broadcast a task status update."""
        message = {
            "type": "task_update",
            "task_id": task_id,
            "status": status,
            "progress": progress,
        }
        await self.broadcast(project_id, message)

    async def broadcast_log_entry(self, project_id: str, level: str, message_text: str, task_id: str = None):
        """Broadcast a log entry."""
        message = {
            "type": "log_entry",
            "level": level,
            "message": message_text,
            "task_id": task_id,
        }
        await self.broadcast(project_id, message)

    async def broadcast_execution_state(self, project_id: str, state: str, details: dict = None):
        """Broadcast execution state change."""
        message = {
            "type": "execution_state",
            "state": state,
            "details": details or {},
        }
        await self.broadcast(project_id, message)

    async def request_user_input(self, project_id: str, prompt_id: str, prompt_type: str, prompt_message: str, fields: list):
        """Request user input via WebSocket."""
        message = {
            "type": "user_input_required",
            "prompt_id": prompt_id,
            "prompt_type": prompt_type,
            "message": prompt_message,
            "fields": fields,
        }
        await self.broadcast(project_id, message)

    async def broadcast_aftermath_prompt(self, project_id: str, completion_details: dict):
        """Broadcast aftermath agent prompt (project completed)."""
        message = {
            "type": "aftermath_prompt",
            "details": completion_details,
        }
        await self.broadcast(project_id, message)


# Global connection manager instance
manager = ConnectionManager()


def get_websocket_manager() -> ConnectionManager:
    """Get the global WebSocket manager instance."""
    return manager
