from fastapi import WebSocket, WebSocketDisconnect
from typing import List, Dict, Any
import json
import asyncio
from datetime import datetime
from core.agents.general_verification_agent import GVA_agent
import base64
import os
import logfire

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_message(self, message: Dict[str, Any], websocket: WebSocket):
        await websocket.send_json(message)

    async def broadcast(self, message: Dict[str, Any]):
        for connection in self.active_connections:
            await connection.send_json(message)

manager = ConnectionManager()

async def handle_document_verification(websocket: WebSocket, data: Dict[str, Any]):
    try:
        # Extract file content and save temporarily
        content = base64.b64decode(data['content'])
        filename = data['filename']
        temp_path = f"temp_{filename}"
        
        with open(temp_path, "wb") as f:
            f.write(content)

        # Send initial status
        await manager.send_message({
            "type": "stream_response",
            "data": {
                "status_code": 100,
                "output": "Starting verification process",
                "steps": [{
                    "name": "Document Reception",
                    "status": "completed",
                    "message": "Document received successfully"
                }]
            }
        }, websocket)

        # Process with GVA agent
        verification_info = {
            "document_path": temp_path,
            "filename": filename,
            "timestamp": datetime.utcnow().isoformat()
        }

        # Send processing status
        await manager.send_message({
            "type": "stream_response",
            "data": {
                "status_code": 102,
                "output": "Processing document",
                "steps": [{
                    "name": "Document Reception",
                    "status": "completed",
                    "message": "Document received successfully"
                }, {
                    "name": "Verification",
                    "status": "in_progress",
                    "message": "Verifying document authenticity"
                }]
            }
        }, websocket)

        # Get verification result
        result = await GVA_agent.run(f"Verify the authenticity of the document at {temp_path}")

        # Clean up temporary file
        if os.path.exists(temp_path):
            os.remove(temp_path)

        # Send final result
        status_code = 200 if not result.errors else 500
        await manager.send_message({
            "type": "stream_response",
            "data": {
                "status_code": status_code,
                "output": "Verification completed",
                "steps": [{
                    "name": "Document Reception",
                    "status": "completed",
                    "message": "Document received successfully"
                }, {
                    "name": "Verification",
                    "status": "completed",
                    "message": "Document verification completed"
                }, {
                    "name": "Result",
                    "status": "completed",
                    "message": str(result.verification_status) if result.verification_status else str(result.errors)
                }]
            }
        }, websocket)

    except Exception as e:
        logfire.error(f"Error in document verification: {str(e)}")
        await manager.send_message({
            "type": "error",
            "data": {
                "output": f"Error during verification: {str(e)}"
            }
        }, websocket)

async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_json()
            if data["type"] == "document_verification":
                await handle_document_verification(websocket, data["data"])
            else:
                await manager.send_message({
                    "type": "error",
                    "data": {
                        "output": f"Unknown message type: {data['type']}"
                    }
                }, websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logfire.error(f"WebSocket error: {str(e)}")
        manager.disconnect(websocket) 