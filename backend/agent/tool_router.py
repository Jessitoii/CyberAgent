import logging
from typing import Dict, Any, Type
from backend.tools.base import BaseTool, ToolResult
from backend.tools.shell_tools import NmapTool, SqlmapTool, CurlTool, WhoIsTool
from backend.tools.browser_tools import (
    PageScraperTool,
    TechFingerprintTool,
    FormFinderTool,
)
from backend.tools.code_executor import CodeExecutorTool
from backend.tools.exploit_tools import (
    PathTraversalTool,
    XSSTool,
    SQLiManualTool,
    AuthBypassTool,
)
from backend.tools.kali_tool import KaliTool


logger = logging.getLogger(__name__)


class ToolRouter:
    def __init__(self):
        self.tools: Dict[str, BaseTool] = {}
        self._register_tools()

    def _register_tools(self):
        """Manually register all available tool classes"""
        tool_classes = [
            NmapTool,
            SqlmapTool,
            CurlTool,
            WhoIsTool,
            PageScraperTool,
            TechFingerprintTool,
            FormFinderTool,
            CodeExecutorTool,
            PathTraversalTool,
            XSSTool,
            SQLiManualTool,
            AuthBypassTool,
            KaliTool,
        ]

        for tool_cls in tool_classes:
            tool_instance = tool_cls()
            self.tools[tool_instance.name] = tool_instance
            logger.info(f"Registered tool: {tool_instance.name}")

    async def route(
        self, tool_name: str, args: Dict[str, Any], session_id: str
    ) -> ToolResult:
        """Finds and executes the requested tool"""
        if tool_name not in self.tools:
            return ToolResult(
                success=False,
                output=f"Tool '{tool_name}' not found.",
                artifact_path="",
                findings=[],
            )

        tool = self.tools[tool_name]
        try:
            # ReAct tools usually get their arguments as a dict from the LLM
            return await tool.run(session_id, **args)
        except Exception as e:
            logger.exception(f"Error running tool {tool_name}")
            return ToolResult(
                success=False,
                output=f"Error executing {tool_name}: {str(e)}",
                artifact_path="",
                findings=[],
            )

    def get_tool_definitions(self) -> str:
        """Returns a string description of all tools for the LLM prompt"""
        definitions = []
        for name, tool in self.tools.items():
            definitions.append(f"- {name}: {tool.description}")
        return "\n".join(definitions)
