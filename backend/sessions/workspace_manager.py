import os
import json
import shutil
from pathlib import Path
from typing import Dict, Any, List
from config import settings


class WorkspaceManager:
    def __init__(self, workspaces_dir: str = settings.WORKSPACES_DIR):
        self.workspaces_dir = Path(workspaces_dir)
        self.workspaces_dir.mkdir(parents=True, exist_ok=True)

    def get_workspace_path(self, session_id: str) -> Path:
        return self.workspaces_dir / session_id

    async def create(self, session_id: str) -> str:
        """
        Creates full directory tree per contracts
        """
        workspace_path = self.get_workspace_path(session_id)

        # Define directory structure
        dirs = [".agent", "scans", "exploits", "loot", "artifacts", "reports"]

        for d in dirs:
            (workspace_path / d).mkdir(parents=True, exist_ok=True)

        # Initialize .agent files
        agent_dir = workspace_path / ".agent"
        (agent_dir / "plan.json").write_text(json.dumps({"tasks": []}))
        (agent_dir / "findings.json").write_text(json.dumps([]))
        (agent_dir / "context.json").write_text(json.dumps([]))

        return str(workspace_path)

    async def write(self, session_id: str, relative_path: str, content: str) -> str:
        """
        Writes file + notifies frontend
        """
        workspace_path = self.get_workspace_path(session_id)
        file_path = workspace_path / relative_path

        # Ensure parent directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)

        file_path.write_text(content)

        # Notify frontend
        from backend.sessions.ws_handler import manager

        await manager.send_message(
            session_id,
            {
                "type": "observe",
                "output": f"File written: {relative_path}",
                "target": "editor",
            },
        )

        return str(file_path)

    async def read(self, session_id: str, relative_path: str) -> str:
        """
        Returns file content for Monaco
        """
        workspace_path = self.get_workspace_path(session_id)
        file_path = workspace_path / relative_path

        if not file_path.exists():
            raise FileNotFoundError(
                f"File {relative_path} not found in workspace {session_id}"
            )

        return file_path.read_text()

    async def tree(self, session_id: str) -> List[Dict[str, Any]]:
        """
        Returns file tree for explorer panel
        """
        workspace_path = self.get_workspace_path(session_id)

        if not workspace_path.exists():
            return []

        def get_nodes(path: Path) -> List[Dict[str, Any]]:
            nodes = []
            for item in path.iterdir():
                # Skip __pycache__ etc if any
                if item.name.startswith("__"):
                    continue

                node = {
                    "name": item.name,
                    "id": str(item.relative_to(workspace_path)).replace("\\", "/"),
                    "type": "directory" if item.is_dir() else "file",
                }

                if item.is_dir():
                    node["children"] = get_nodes(item)

                nodes.append(node)
            return sorted(nodes, key=lambda x: (x["type"] != "directory", x["name"]))

        return get_nodes(workspace_path)


workspace_manager = WorkspaceManager()
