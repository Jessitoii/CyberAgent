import docker
import os
import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional
from backend.tools.base import BaseTool, ToolResult, Finding


class CodeExecutorTool(BaseTool):
    @property
    def name(self) -> str:
        return "code_executor"

    @property
    def description(self) -> str:
        return "Executes Python code in a secure, isolated Docker sandbox. Args: code (required)"

    async def _save_artifact(self, session_id: str, code: str, output: str) -> str:
        workspace_root = os.path.abspath(
            os.path.join(os.getcwd(), "workspaces", session_id)
        )
        artifacts_dir = os.path.join(workspace_root, "artifacts")
        os.makedirs(artifacts_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        artifact_filename = f"code_executor_{timestamp}.py"
        artifact_path = os.path.join(artifacts_dir, artifact_filename)

        content = f"# Execution Timestamp: {datetime.now().isoformat()}\n\n# --- CODE ---\n{code}\n\n# --- OUTPUT ---\n{output}"
        with open(artifact_path, "w", encoding="utf-8") as f:
            f.write(content)

        return os.path.join("artifacts", artifact_filename)

    async def run(self, session_id: str, code: str) -> ToolResult:
        try:
            client = docker.from_env()
        except Exception as e:
            return ToolResult(
                success=False,
                output=f"Docker client initialization failed: {str(e)}",
                artifact_path="",
                findings=[],
            )

        # Basic container configuration
        image = "python:3.12-slim"
        container_name = f"hacker_agent_{session_id}_{int(datetime.now().timestamp())}"

        try:
            # Create and start container asynchronously in a separate thread if needed
            # For simplicity, we use the synchronous SDK but wrap it in an executor if necessary.
            # Here we follow the async-first rule.
            loop = asyncio.get_event_loop()

            def run_in_docker():
                container = client.containers.run(
                    image=image,
                    command=["python", "-c", code],
                    name=container_name,
                    detach=True,
                    network_disabled=True,  # Security measure
                    mem_limit="128m",
                    cpu_period=100000,
                    cpu_quota=20000,  # Max 20% of one CPU
                )

                try:
                    # Wait for container with timeout
                    # status = container.wait(timeout=30)
                    # Instead of wait, we'll poll to allow for manual interruption if needed
                    # but for this tool, wait is fine if handled.
                    # Synchronous wait(timeout=30) will raise a ConnectionTimeout/ReadTimeout or similar?
                    # Actually container.wait returns result.

                    exit_code = -1
                    try:
                        res = container.wait(timeout=30)
                        exit_code = res.get("StatusCode", -1)
                        logs = container.logs(stdout=True, stderr=True).decode(
                            errors="ignore"
                        )
                    except Exception as wait_exc:
                        # Timeout logic
                        logs = f"Execution timed out (30s) or failed: {str(wait_exc)}"
                        exit_code = 124  # Common timeout exit code

                    return exit_code, logs
                finally:
                    try:
                        container.remove(force=True)
                    except:
                        pass

            exit_code, logs = await loop.run_in_executor(None, run_in_docker)

            artifact_path = await self._save_artifact(session_id, code, logs)

            return ToolResult(
                success=exit_code == 0,
                output=logs,
                artifact_path=artifact_path,
                findings=[],
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output=f"Internal Docker error: {str(e)}",
                artifact_path="",
                findings=[],
            )
