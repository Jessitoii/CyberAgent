import asyncio
import httpx
import os
import shutil


async def test_session_creation():
    # Target URL (ensure server is running or we'll mock it if not)
    # Actually, I'll test the classes directly to avoid network issues or if user didn't start server yet.
    from backend.sessions.session_manager import session_manager
    from backend.sessions.workspace_manager import workspace_manager
    from config import settings

    # Cleanup previous workspaces if any for this test
    # settings.WORKSPACES_DIR is "workspaces"
    test_target = "127.0.0.1"

    session = await session_manager.create_session(test_target)
    print(f"Created session: {session.session_id}")
    print(f"Workspace path: {session.workspace_path}")

    # Check if directories exist
    required_dirs = [".agent", "scans", "exploits", "loot", "artifacts", "reports"]
    for d in required_dirs:
        p = os.path.join(session.workspace_path, d)
        if os.path.isdir(p):
            print(f"Directory {d} exists.")
        else:
            print(f"Directory {d} MISSIONG!")
            exit(1)

    # Check if .agent files exist
    agent_files = ["plan.json", "findings.json", "context.json"]
    for f in agent_files:
        p = os.path.join(session.workspace_path, ".agent", f)
        if os.path.isfile(p):
            print(f"File {f} exists.")
        else:
            print(f"File {f} MISSING!")
            exit(1)

    print("Test passed!")


if __name__ == "__main__":
    asyncio.run(test_session_creation())
