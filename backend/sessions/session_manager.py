from dataclasses import dataclass, asdict
from typing import Dict, Literal, Optional
from datetime import datetime
import uuid
from backend.sessions.workspace_manager import workspace_manager


@dataclass
class Session:
    session_id: str
    target: str
    status: Literal["idle", "running", "done", "error"]
    created_at: str
    workspace_path: str
    name: Optional[str] = None


class SessionManager:
    def __init__(self):
        # In-memory session store
        self.sessions: Dict[str, Session] = {}

    async def create_session(self, target: str, name: Optional[str] = None) -> Session:
        """
        Creates a session, spawns workspace, returns Session
        """
        session_id = str(uuid.uuid4())

        # Create workspace directory tree
        workspace_path = await workspace_manager.create(session_id)

        session = Session(
            session_id=session_id,
            target=target,
            status="idle",
            created_at=datetime.now().isoformat(),
            workspace_path=workspace_path,
            name=name,
        )

        self.sessions[session_id] = session
        return session

    async def get_session(self, session_id: str) -> Optional[Session]:
        """
        Returns Session or None
        """
        return self.sessions.get(session_id)

    async def terminate_session(self, session_id: str):
        """
        Kills agent loop (placeholder for now), keeps workspace
        """
        if session_id in self.sessions:
            # Implement LLM/Agent loop termination logic here
            # For now, just update status or remove if necessary
            # self.sessions[session_id].status = "done"
            # Actually keep the session in the session list to retrieve its status
            session = self.sessions[session_id]
            session.status = "done"

    async def list_sessions(self) -> Dict[str, Session]:
        return self.sessions


session_manager = SessionManager()
