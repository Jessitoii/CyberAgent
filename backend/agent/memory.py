import json
import os
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Literal


@dataclass
class Finding:
    severity: Literal["critical", "high", "medium", "low"]
    type: str  # "sqli", "xss", "open_port", "cve", ...
    target: str
    detail: str
    evidence: str  # artifact path or raw snippet
    timestamp: str = None

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


class Memory:
    def __init__(self, workspace_path: str):
        self.workspace_path = workspace_path
        self.agent_dir = os.path.join(workspace_path, ".agent")
        self.findings_path = os.path.join(self.agent_dir, "findings.json")
        self.context_path = os.path.join(self.agent_dir, "context.json")

        # Ensure .agent dir exists
        os.makedirs(self.agent_dir, exist_ok=True)

        # Initialize files if they don't exist
        for path in [self.findings_path, self.context_path]:
            if not os.path.exists(path):
                with open(path, "w") as f:
                    json.dump([], f)

    async def add_step(self, step: Dict[str, Any]):
        """Appends a ReAct step to context.json"""
        steps = await self._read_json(self.context_path)
        steps.append(step)
        await self._write_json(self.context_path, steps)

    async def get_recent(self, n: int) -> List[Dict[str, Any]]:
        """Returns the last N steps from context.json"""
        steps = await self._read_json(self.context_path)
        return steps[-n:] if n > 0 else steps

    async def add_finding(self, finding: Finding):
        """Appends a new finding to findings.json if it doesn't already exist"""
        findings = await self._read_json(self.findings_path)

        # Check for duplicates (same type + target + detail)
        for existing in findings:
            if (
                existing.get("type") == finding.type
                and existing.get("target") == finding.target
                and existing.get("detail") == finding.detail
            ):
                return  # Skip duplicate

        findings.append(asdict(finding))
        await self._write_json(self.findings_path, findings)

    async def get_findings(self) -> List[Dict[str, Any]]:
        """Returns all findings from findings.json"""
        return await self._read_json(self.findings_path)

    async def _read_json(self, path: str) -> List:
        try:
            with open(path, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    async def _write_json(self, path: str, data: Any):
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
