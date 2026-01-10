"""
WebSocket API endpoints for real-time communication.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.websocket.manager import manager

router = APIRouter()


@router.websocket("/ws/")
async def global_websocket_endpoint(websocket: WebSocket):
    """
    Global WebSocket connection for general updates.
    For project-specific updates, use /ws/{project_id}.
    """
    await websocket.accept()

    try:
        # Send welcome message
        await websocket.send_json({
            "type": "connected",
            "message": "Connected to AutoCoder",
        })

        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Receive messages from client
                data = await websocket.receive_json()

                # Handle different message types
                message_type = data.get("type")

                if message_type == "ping":
                    await websocket.send_json({"type": "pong"})

            except WebSocketDisconnect:
                break
            except Exception as e:
                print(f"Error handling websocket message: {e}")
                await websocket.send_json(
                    {"type": "error", "message": str(e)}
                )
    finally:
        try:
            await websocket.close()
        except:
            pass


@router.websocket("/ws/{project_id}")
async def websocket_endpoint(websocket: WebSocket, project_id: str):
    """
    WebSocket connection for real-time project updates.

    Message types sent to clients:
    - task_update: Task status changed
    - log_entry: New log message
    - execution_state: Execution state changed
    - user_input_required: System needs user input
    - aftermath_prompt: Project completed, gather feedback

    Clients can send:
    - ping: Keep-alive ping
    - pong: Response to server ping
    """
    await manager.connect(websocket, project_id)

    try:
        # Send welcome message
        await manager.send_personal_message(
            {
                "type": "connected",
                "project_id": project_id,
                "message": f"Connected to project {project_id}",
            },
            websocket,
        )

        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Receive messages from client
                data = await websocket.receive_json()

                # Handle different message types
                message_type = data.get("type")

                if message_type == "ping":
                    await manager.send_personal_message({"type": "pong"}, websocket)

                elif message_type == "user_input_response":
                    # User responded to input request
                    # This will be handled by execution engine in later phases
                    prompt_id = data.get("prompt_id")
                    response = data.get("response")
                    print(f"Received user input response: {prompt_id} = {response}")

                elif message_type == "aftermath_response":
                    # User responded to aftermath prompt
                    satisfaction = data.get("satisfied", True)
                    changes = data.get("change_requests", [])
                    print(f"Aftermath response: satisfied={satisfaction}, changes={len(changes)}")

            except WebSocketDisconnect:
                break
            except Exception as e:
                print(f"Error handling websocket message: {e}")
                # Send error to client
                await manager.send_personal_message(
                    {"type": "error", "message": str(e)}, websocket
                )

    finally:
        await manager.disconnect(websocket, project_id)
