#!/usr/bin/env python3
"""
Simple WebSocket test client for AutoCoder.
"""
import asyncio
import websockets
import json

async def test_websocket():
    """Test WebSocket connection to AutoCoder backend."""
    uri = "ws://localhost:8000/ws/test-project-123"

    print(f"🔌 Connecting to {uri}...")

    try:
        async with websockets.connect(uri) as websocket:
            # Wait for connection message
            response = await websocket.recv()
            data = json.loads(response)
            print(f"✅ Connected: {data}")

            # Send a ping
            await websocket.send(json.dumps({"type": "ping"}))
            print("📤 Sent ping")

            # Wait for pong
            response = await websocket.recv()
            data = json.loads(response)
            print(f"📥 Received: {data}")

            # Send user input response test
            await websocket.send(json.dumps({
                "type": "user_input_response",
                "prompt_id": "test-prompt-1",
                "response": {"test": "data"}
            }))
            print("📤 Sent user input response test")

            print("\n✅ WebSocket test successful!")

    except Exception as e:
        print(f"❌ WebSocket test failed: {e}")
        return False

    return True

if __name__ == "__main__":
    result = asyncio.run(test_websocket())
    exit(0 if result else 1)
