from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict
from typing import Literal, List, Dict, Any, Optional
from datetime import datetime


@dataclass
class ToolResult:
    success: bool
    output: str
    artifact_path: str
    findings: List[Dict[str, Any]]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Finding:
    severity: Literal["critical", "high", "medium", "low"]
    type: str  # "sqli", "xss", "open_port", "cve", ...
    target: str
    detail: str
    evidence: str  # artifact path or raw snippet
    timestamp: str = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class BaseTool(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        pass

    @abstractmethod
    async def run(self, session_id: str, **kwargs) -> ToolResult:
        pass
