import asyncio
import logging
from typing import Dict, Any, List, Optional
from fastapi import (
    APIRouter,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
    BackgroundTasks,
)
from pydantic import BaseModel
from backend.sessions.session_manager import session_manager, Session
from backend.sessions.workspace_manager import workspace_manager
from backend.sessions.ws_handler import manager
from backend.agent.orchestrator import Orchestrator
from backend.agent.llm import LLMClient
from backend.agent.tool_router import ToolRouter

# Initialize shared components
llm_client = LLMClient()
tool_router = ToolRouter()

router = APIRouter(prefix="/sessions", tags=["sessions"])


class CreateSessionRequest(BaseModel):
    target: str
    name: Optional[str] = None


class MessageRequest(BaseModel):
    message: str


@router.post("")
async def create_session(request: CreateSessionRequest):
    """
    POST /sessions → create session
    """
    session = await session_manager.create_session(request.target, request.name)
    return session


@router.get("/{session_id}")
async def get_session(session_id: str):
    """
    GET /sessions/{id} → get session state
    """
    session = await session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.delete("/{session_id}")
async def terminate_session(session_id: str):
    """
    DELETE /sessions/{id} → terminate session
    """
    session = await session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    await session_manager.terminate_session(session_id)
    return {"message": "Session terminated"}


@router.get("/{session_id}/workspace")
async def get_workspace_tree(session_id: str):
    """
    GET /sessions/{id}/workspace → get workspace tree
    """
    session = await session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    tree = await workspace_manager.tree(session_id)
    return tree


@router.websocket("/{session_id}/stream")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    WS /sessions/{id}/stream → real-time agent stream
    """
    # Verify session before accepting?
    session = await session_manager.get_session(session_id)
    if not session:
        # Cannot normally raise HTTPException in WS like this before accept
        # But we'll try to accept and then close if session is invalid
        await websocket.accept()
        await websocket.close(code=1008, reason="Session not found")
        return

    await manager.connect(session_id, websocket)
    try:
        while True:
            # Keep connection alive, or handle incoming messages if needed
            data = await websocket.receive_text()
            # Handle user commands via WS if needed
            # For now, we'll just ignore or echo back
    except WebSocketDisconnect:
        manager.disconnect(session_id, websocket)


@router.post("/{session_id}/message")
async def send_message(
    session_id: str, request: MessageRequest, background_tasks: BackgroundTasks
):
    """
    POST /sessions/{id}/message → send message to agent
    """
    session = await session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Define the callback to stream messages back to the frontend via WebSocket
    async def emit_callback(msg: Dict[str, Any]):
        await manager.send_message(session_id, msg)

    # Initialize the Orchestrator for this task
    orchestrator = Orchestrator(
        session_id=session_id,
        target=session.target,
        workspace_path=session.workspace_path,
        llm_client=llm_client,
        tool_router=tool_router,
        emit_callback=emit_callback,
    )

    # Run the orchestrator as a background task
    async def run_with_error_handling():
        try:
            await orchestrator.run(request.message)
        except Exception as e:
            logging.getLogger(__name__).exception(
                f"Orchestrator failed for session {session_id}: {e}"
            )
            await emit_callback({"type": "error", "message": str(e)})

    background_tasks.add_task(run_with_error_handling)

    return {"status": "sent"}
