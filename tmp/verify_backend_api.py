import asyncio
import httpx
import websockets
import json
import os
import subprocess
import time


async def verify():
    print("Starting FastAPI server in background...")
    # Using python -m uvicorn to ensure it's in path
    server_process = subprocess.Popen(
        [
            "python",
            "-m",
            "uvicorn",
            "backend.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ],
        # cwd expects absolute path if not in current dir
        cwd=os.getcwd(),
        env={**os.environ, "PYTHONPATH": "."},
    )

    # Wait for server to start
    await asyncio.sleep(3)

    try:
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000") as client:
            # 1. Test Root
            print("Checking Root...")
            resp = await client.get("/")
            assert resp.status_code == 200
            print("Root OK.")

            # 2. Test Session Creation
            print("Creating Session...")
            resp = await client.post("/sessions", json={"target": "127.0.0.1"})
            assert resp.status_code == 200
            session_data = resp.json()
            session_id = session_data["session_id"]
            print(f"Session Created: {session_id}")

            # Verify workspace exists
            workspace_path = session_data["workspace_path"]
            assert os.path.exists(workspace_path)
            print(f"Workspace exists at {workspace_path}")

            # 3. Test WebSocket connection
            print("Testing WebSocket stream...")
            uri = f"ws://127.0.0.1:8000/sessions/{session_id}/stream"
            async with websockets.connect(uri) as ws:
                print("WS Connected!")

                # Test the write functionality and if it notifies via WS
                # Since we don't have an endpoint for 'write' directly
                # (it's internal for backend), we can test 'get_workspace_tree'
                print("Checking Workspace Tree...")
                resp = await client.get(f"/sessions/{session_id}/workspace")
                assert resp.status_code == 200
                tree = resp.json()
                print(f"Workspace tree: {len(tree)} items at root.")

                # Close connection
                print("Closing WS...")

            print("All basic Backend tests passed!")

    finally:
        print("Terminating server...")
        server_process.terminate()
        server_process.wait()


if __name__ == "__main__":
    asyncio.run(verify())
