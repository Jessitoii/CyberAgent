import asyncio
import os
import re
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from backend.tools.base import BaseTool, ToolResult, Finding

logger = logging.getLogger(__name__)


class KaliContainerManager:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(KaliContainerManager, cls).__new__(cls)
        return cls._instance

    async def ensure_container(self):
        if self._initialized:
            return

        # Check if container is running
        process = await asyncio.create_subprocess_exec(
            "docker",
            "ps",
            "-a",
            "--filter",
            "name=kali-agent",
            "--format",
            "{{.Status}}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await process.communicate()
        status = stdout.decode().strip()

        if not status:
            # Create container
            logger.info("Creating kali-agent container...")
            create_process = await asyncio.create_subprocess_exec(
                "docker",
                "run",
                "-d",
                "--name",
                "kali-agent",
                "--network",
                "host",
                "kalilinux/kali-rolling",
                "tail",
                "-f",
                "/dev/null",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await create_process.communicate()

            # Install essential tools
            logger.info("Installing essential tools in kali-agent...")
            install_cmd = (
                "apt-get update && apt-get install -y nmap nikto gobuster hydra sqlmap "
                "netcat-openbsd curl wget whois dnsrecon subfinder"
            )
            install_process = await asyncio.create_subprocess_exec(
                "docker",
                "exec",
                "kali-agent",
                "/bin/bash",
                "-c",
                install_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await install_process.communicate()
        elif "Up" not in status:
            # Start existing container
            logger.info("Starting existing kali-agent container...")
            start_process = await asyncio.create_subprocess_exec(
                "docker",
                "start",
                "kali-agent",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await start_process.communicate()

        self._initialized = True


class KaliTool(BaseTool):
    def __init__(self):
        self.manager = KaliContainerManager()

    @property
    def name(self) -> str:
        return "kali"

    @property
    def description(self) -> str:
        return (
            "Executes any Kali Linux security tool or command inside an isolated Docker container. "
            "Use this for nmap, nikto, gobuster, hydra, sqlmap, metasploit, or any other security tool. "
            "Args: command (required) - the full command to run"
        )

    async def run(self, session_id: str, command: str) -> ToolResult:
        await self.manager.ensure_container()

        # Resolve workspace path
        workspace_root = os.path.abspath(
            os.path.join(os.getcwd(), "workspaces", session_id)
        )
        artifacts_dir = os.path.join(workspace_root, "artifacts")
        os.makedirs(artifacts_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        artifact_filename = f"kali_{timestamp}.txt"
        artifact_path = os.path.join(artifacts_dir, artifact_filename)

        try:
            # Execute command inside the container
            # Using /bin/bash -c for complex commands
            process = await asyncio.create_subprocess_exec(
                "docker",
                "exec",
                "kali-agent",
                "/bin/bash",
                "-c",
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), timeout=120
                )
                output = stdout.decode(errors="ignore") + stderr.decode(errors="ignore")
                success = process.returncode == 0
            except asyncio.TimeoutError:
                process.kill()
                output = "Command timed out after 120 seconds."
                success = False
        except Exception as e:
            output = f"Error executing kali command: {str(e)}"
            success = False

        # Save to artifact
        with open(artifact_path, "w", encoding="utf-8") as f:
            f.write(output)

        # Extract findings
        findings = self._extract_findings(
            output, command, os.path.join("artifacts", artifact_filename)
        )

        return ToolResult(
            success=success,
            output=output,
            artifact_path=os.path.join("artifacts", artifact_filename),
            findings=findings,
        )

    def _extract_findings(
        self, output: str, command: str, artifact_rel_path: str
    ) -> List[Dict[str, Any]]:
        findings = []

        # Simple pattern matching for common findings

        # Open ports (nmap)
        open_ports = re.findall(r"(\d+)/(tcp|udp)\s+open", output)
        for port, proto in open_ports:
            findings.append(
                Finding(
                    severity="low",
                    type="open_port",
                    target=f"Target from: {command}",
                    detail=f"Found open port {port}/{proto} via Kali tool",
                    evidence=artifact_rel_path,
                ).to_dict()
            )

        # SQL Injection (sqlmap)
        if "is vulnerable" in output.lower() or "sql injection" in output.lower():
            findings.append(
                Finding(
                    severity="high",
                    type="sqli",
                    target=f"Target from: {command}",
                    detail="Potential SQL injection vulnerability detected",
                    evidence=artifact_rel_path,
                ).to_dict()
            )

        # Directories (gobuster/dirb)
        if "Found:" in output or "(Status: 200)" in output:
            findings.append(
                Finding(
                    severity="medium",
                    type="info_leak",
                    target=f"Target from: {command}",
                    detail="Interesting directories or files discovered",
                    evidence=artifact_rel_path,
                ).to_dict()
            )

        return findings
