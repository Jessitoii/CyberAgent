from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List, Any
import json
import logging


class ConnectionManager:
    def __init__(self):
        # session_id -> list of active connections for this session
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, session_id: str, websocket: WebSocket):
        await websocket.accept()
        if session_id not in self.active_connections:
            self.active_connections[session_id] = []
        self.active_connections[session_id].append(websocket)

    def disconnect(self, session_id: str, websocket: WebSocket):
        if session_id in self.active_connections:
            self.active_connections[session_id].remove(websocket)
            if not self.active_connections[session_id]:
                del self.active_connections[session_id]

    async def send_message(self, session_id: str, message: Dict[str, Any]):
        """
        Streams message to all active connections for this session
        """
        if session_id in self.active_connections:
            for connection in self.active_connections[session_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logging.error(f"Error sending WebSocket message: {e}")

    async def stream_agent_step(self, session_id: str, step_data: Dict[str, Any]):
        """
        Streams typed agent step according to contracts
        """
        # Ensure it follows the message protocol
        # Protocol keys: type, content/tool/args/output/target...
        await self.send_message(session_id, step_data)


manager = ConnectionManager()
