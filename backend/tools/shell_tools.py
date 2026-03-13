import asyncio
import os
import re
import nmap
from datetime import datetime
from typing import List, Dict, Any, Optional
from backend.tools.base import BaseTool, ToolResult, Finding


class ShellTool(BaseTool):
    async def _execute(
        self, session_id: str, command: List[str], tool_name: str, target: str
    ) -> ToolResult:
        # Resolve workspace path
        workspace_root = os.path.abspath(
            os.path.join(os.getcwd(), "workspaces", session_id)
        )
        scans_dir = os.path.join(workspace_root, "scans")
        artifacts_dir = os.path.join(workspace_root, "artifacts")

        os.makedirs(scans_dir, exist_ok=True)
        os.makedirs(artifacts_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        artifact_filename = f"{tool_name}_{timestamp}.txt"
        artifact_path = os.path.join(artifacts_dir, artifact_filename)

        try:
            process = await asyncio.create_subprocess_exec(
                *command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()
            output = stdout.decode(errors="ignore") + stderr.decode(errors="ignore")
            success = process.returncode == 0
        except Exception as e:
            output = str(e)
            success = False

        with open(artifact_path, "w") as f:
            f.write(output)

        return ToolResult(
            success=success,
            output=output,
            artifact_path=os.path.join("artifacts", artifact_filename),
            findings=[],
        )


class NmapTool(ShellTool):
    @property
    def name(self) -> str:
        return "nmap"

    @property
    def description(self) -> str:
        return "Scans target for open ports. Args: target (required), ports (optional, e.g. '80,443' or '1-1000'), scripts (optional, e.g. 'vuln'), timeout (optional, default 120)"

    async def run(
        self,
        session_id: str,
        target: str,
        scan_type: str = "default",
        ports: Optional[str] = None,
        scripts: Optional[str] = None,
        timeout: int = 120,
    ) -> ToolResult:
        if isinstance(timeout, str):
            timeout = int(timeout) if timeout else 120

        if ports == "":
            ports = None

        # Resolve workspace path
        workspace_root = os.path.abspath(
            os.path.join(os.getcwd(), "workspaces", session_id)
        )
        artifacts_dir = os.path.join(workspace_root, "artifacts")
        os.makedirs(artifacts_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        artifact_filename = f"nmap_{timestamp}.txt"
        artifact_path = os.path.join(artifacts_dir, artifact_filename)

        arguments = "-sV"
        if scripts:
            arguments += f" --script {scripts}"
        else:
            arguments += " -sC"

        if ports:
            arguments += f" -p {ports}"
        elif scan_type == "full":
            arguments += " -p 1-1000"

        try:

            def do_scan():
                nm_scanner = nmap.PortScanner()
                nm_scanner.scan(hosts=target, arguments=arguments)
                return nm_scanner

            # Run scan in a separate thread to avoid blocking the event loop
            try:
                nm = await asyncio.wait_for(
                    asyncio.to_thread(do_scan),
                    timeout=timeout,
                )
            except asyncio.TimeoutError:
                output = f"Tool timed out after {timeout} seconds."
                with open(artifact_path, "w") as f:
                    f.write(output)
                return ToolResult(
                    success=False,
                    output=output,
                    artifact_path=os.path.join("artifacts", artifact_filename),
                    findings=[],
                )

            # Create a string representation for the artifact
            output = f"Nmap scan report for {target}\n"
            output += f"Scan arguments: {arguments}\n\n"

            findings = []
            for host in nm.all_hosts():
                output += f"Host: {host} ({nm[host].hostname()})\n"
                output += f"State: {nm[host].state()}\n"

                for proto in nm[host].all_protocols():
                    output += f"Protocol: {proto}\n"
                    lport = nm[host][proto].keys()
                    for port in sorted(lport):
                        state = nm[host][proto][port]["state"]
                        name = nm[host][proto][port]["name"]
                        product = nm[host][proto][port]["product"]
                        version = nm[host][proto][port]["version"]

                        port_info = f"port: {port}/{proto}\tstate: {state}\tservice: {name}\tvendor: {product}\tversion: {version}"
                        output += f"{port_info}\n"

                        if state == "open":
                            findings.append(
                                Finding(
                                    severity="low",
                                    type="open_port",
                                    target=f"{host}:{port}",
                                    detail=f"Found open port {port} running {name} ({product} {version})",
                                    evidence=os.path.join(
                                        "artifacts", artifact_filename
                                    ),
                                ).to_dict()
                            )

            success = True
        except Exception as e:
            output = f"Nmap error: {str(e)}"
            findings = []
            success = False

        with open(artifact_path, "w") as f:
            f.write(output)

        return ToolResult(
            success=success,
            output=output,
            artifact_path=os.path.join("artifacts", artifact_filename),
            findings=findings,
        )


class SqlmapTool(ShellTool):
    @property
    def name(self) -> str:
        return "sqlmap"

    @property
    def description(self) -> str:
        return (
            "Automatic SQL injection and database takeover tool. Args: url (required)"
        )

    async def run(self, session_id: str, url: str) -> ToolResult:
        command = ["sqlmap", "-u", url, "--batch", "--random-agent"]
        result = await self._execute(session_id, command, "sqlmap", url)

        if "is vulnerable" in result.output.lower():
            finding = Finding(
                severity="high",
                type="sqli",
                target=url,
                detail="SQL injection vulnerability detected",
                evidence=result.artifact_path,
            )
            result.findings.append(finding.to_dict())

        return result


class CurlTool(ShellTool):
    @property
    def name(self) -> str:
        return "curl"

    @property
    def description(self) -> str:
        return "HTTP request tool. Args: url (required), method (optional, default 'GET'), data (optional)"

    async def run(
        self, session_id: str, url: str, method: str = "GET", data: str = None
    ) -> ToolResult:
        command = ["curl", "-i", "-X", method, url]
        if data:
            command.extend(["-d", data])

        result = await self._execute(session_id, command, "curl", url)

        # Check for interesting headers
        if "Server:" in result.output:
            server = re.search(r"Server: (.*)", result.output)
            if server:
                result.findings.append(
                    Finding(
                        severity="low",
                        type="tech_leak",
                        target=url,
                        detail=f"Server header leaked: {server.group(1).strip()}",
                        evidence=result.artifact_path,
                    ).to_dict()
                )

        return result


class WhoIsTool(ShellTool):
    @property
    def name(self) -> str:
        return "whois"

    @property
    def description(self) -> str:
        return "Domain information lookup tool. Args: domain (required)"

    async def run(self, session_id: str, domain: str) -> ToolResult:
        command = ["whois", domain]
        result = await self._execute(session_id, command, "whois", domain)
        return result
