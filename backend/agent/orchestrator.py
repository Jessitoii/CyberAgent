import json
import logging
import asyncio
from typing import Dict, Any, List, Optional, Callable
from dataclasses import asdict

from .llm import LLMClient
from .memory import Memory, Finding
from .planner import Planner
from .tool_router import ToolRouter

logger = logging.getLogger(__name__)


class Orchestrator:
    def __init__(
        self,
        session_id: str,
        target: str,
        workspace_path: str,
        llm_client: LLMClient,
        tool_router: ToolRouter,
        emit_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
    ):
        self.session_id = session_id
        self.target = target
        self.workspace_path = workspace_path
        self.llm_client = llm_client
        self.tool_router = tool_router
        self.emit_callback = emit_callback

        self.memory = Memory(workspace_path)
        self.planner = Planner(workspace_path, llm_client)
        self.max_steps = 20

    async def run(self, goal: str):
        """Starts the ReAct loop to achieve the goal"""
        logger.info(
            f"Starting orchestration for session {self.session_id} on target {self.target}"
        )

        # 1. Update session status
        # Note: Ideally we'd have a reference to the session object here or update via manager

        step_count = 0
        no_action_count = 0
        while step_count < self.max_steps:
            step_count += 1

            # 2. THINK: Reason about current state
            workspace_context = await self._generate_context()

            system_prompt = self._get_system_prompt(workspace_context)
            user_prompt = f"Goal: {goal}\n\nWhat is your next action?"

            try:
                response = await self.llm_client.call_json(system_prompt, user_prompt)
            except Exception as e:
                logger.exception("LLM call failed")
                await self._emit("error", f"LLM thought failure: {str(e)}")
                break

            thought = response.get("thought", "Thinking...")
            await self._emit("think", thought)

            # Check for DONE
            if response.get("done"):
                summary = response.get("done")
                await self._emit("done", summary)
                break

            # 3. ACT: Call tool
            tool_call = response.get("tool_call")

            if not tool_call and not response.get("done"):
                no_action_count += 1
                if no_action_count >= 3:
                    await self._emit("done", thought)
                    break
                continue

            # Reset counter if we have an action or explicit done
            no_action_count = 0

            if not tool_call:
                # If we get here, tool_call is null but done might NOT be null (handled above at line 66)
                # or we just hit a logic hole. LLM usually returns one or the other.
                # The explicit check for done at line 66 covers most cases.
                break

            tool_name = tool_call.get("name")
            tool_args = tool_call.get("args", {})

            # Handle edge case where LLM returns done as a tool_call
            if tool_name == "done":
                summary = tool_args.get("summary", "Task complete.")
                await self._emit("done", summary)
                break

            await self._emit("act", tool_name, tool_args)

            # 4. OBSERVE: Execute and read output
            tool_result = await self.tool_router.route(
                tool_name, tool_args, self.session_id
            )

            # Update memory with findings
            for f_dict in tool_result.findings:
                finding = Finding(**f_dict)
                await self.memory.add_finding(finding)
                await self._emit("finding", finding.severity, finding.detail)

            # Record step in memory
            step_record = {
                "step": step_count,
                "thought": thought,
                "action": {"tool": tool_name, "args": tool_args},
                "observation": {
                    "output": tool_result.output,
                    "artifact_path": tool_result.artifact_path,
                    "success": tool_result.success,
                },
            }
            await self.memory.add_step(step_record)

            # Emit observation
            await self._emit("observe", tool_result.output)

        if step_count >= self.max_steps:
            await self._emit("done", "Max steps reached without explicit completion.")

    async def _generate_context(self) -> Dict[str, Any]:
        """Injects workspace_context and conversation_history"""
        try:
            plan = await self.planner.get_plan()
        except:
            plan = []

        findings = await self.memory.get_findings()
        recent_steps = await self.memory.get_recent(10)

        # Open artifacts and recent observations
        open_artifacts = []
        recent_observations = []
        history_chain = []

        for s in recent_steps:
            obs = s.get("observation", {})
            action = s.get("action", {})
            thought = s.get("thought", "Thinking...")

            if obs.get("artifact_path"):
                open_artifacts.append(obs["artifact_path"])

            if action.get("tool"):
                # For workspace_context summary
                recent_observations.append(
                    {
                        "tool": action["tool"],
                        "args": action.get("args"),
                        "success": obs.get("success"),
                        "output_summary": (
                            obs.get("output", "")[:200] + "..."
                            if len(obs.get("output", "")) > 200
                            else obs.get("output", "")
                        ),
                    }
                )

                # For conversation_history readable chain
                step_num = s.get("step", "?")
                chain_entry = (
                    f"--- Step {step_num} ---\n"
                    f"THOUGHT: {thought}\n"
                    f"ACT: {action['tool']}({json.dumps(action.get('args', {}))})\n"
                    f"OBSERVE: {obs.get('output', '')[:500]}"
                )
                if len(obs.get("output", "")) > 500:
                    chain_entry += "..."
                history_chain.append(chain_entry)

        workspace_context = {
            "session_id": self.session_id,
            "target": self.target,
            "completed_tasks": [
                t["task"]
                for t in plan
                if isinstance(t, dict) and t.get("status") == "completed"
            ],
            "pending_tasks": [
                t["task"]
                for t in plan
                if isinstance(t, dict) and t.get("status") == "pending"
            ],
            "recent_findings": findings[-5:],
            "recent_observations": recent_observations,
            "open_artifacts": list(set(open_artifacts)),
        }

        return {
            "workspace_context": workspace_context,
            "conversation_history": "\n\n".join(history_chain),
        }

    def _get_system_prompt(self, context_data: Dict[str, Any]) -> str:
        tools = self.tool_router.get_tool_definitions()
        workspace_context = context_data["workspace_context"]
        conversation_history = context_data["conversation_history"]

        return f"""You are an elite autonomous penetration tester. You think like a 
real attacker: methodical, creative, and relentless.

MINDSET:
- Every open port is an opportunity
- Every service version is a potential CVE
- Every finding connects to the next attack vector
- You build attack chains, not just run tools

ATTACK METHODOLOGY (follow this order):
1. RECON: Discover ports, services, versions
2. ANALYZE: For each service found, reason about:
   - Known CVEs for this version
   - Default credentials
   - Misconfigurations
   - Attack surface
3. EXPLOIT: Attempt the most promising attack vector
4. POST-EXPLOIT: If access gained, escalate and explore
5. REPORT: Summarize all findings with severity ratings

REASONING RULES:
- After nmap scan, ALWAYS reason about each discovered service
- If you see port 4899 (Radmin), think: default creds, known CVEs
- If you see port 8000 (HTTP), think: web app vulns, directory traversal
- If you see port 445 (SMB), think: EternalBlue, weak shares
- Never run the same tool twice with same args
- If a tool errors, move on to next attack vector
- Connect findings: open port → service → vulnerability → exploit

RESPONSE FORMAT (strict JSON):
{{
  "thought": "Detailed reasoning. What did I find? What does it mean? What is my next move and why?",
  "tool_call": {{"name": "tool_name", "args": {{...}}}},
  "done": null
}}

OR when finished:
{{
  "thought": "Final analysis",
  "tool_call": null,
  "done": "Complete summary of findings, attack chains discovered, and recommendations"
}}

AVAILABLE TOOLS:
{tools}

CONVERSATION HISTORY (Last 10 steps):
{conversation_history if conversation_history else "No steps yet."}

WORKSPACE CONTEXT:
{json.dumps(workspace_context, indent=2)}

CRITICAL RULES:
- recent_observations shows what you already did — never repeat it
- Think like an attacker, not a scanner
- Every response must advance the attack chain
- Be specific: name the CVE, name the exploit, name the payload"""

    async def _emit(
        self, msg_type: str, content_or_tool: str, args: Optional[Dict[str, Any]] = None
    ):
        """Standardized WebSocket message emission"""
        msg = {"type": msg_type}
        if msg_type == "think":
            msg["content"] = content_or_tool
        elif msg_type == "act":
            msg["tool"] = content_or_tool
            msg["args"] = args or {}
        elif msg_type == "observe":
            msg["output"] = content_or_tool
            msg["target"] = "terminal"
        elif msg_type == "finding":
            msg["severity"] = content_or_tool
            msg["detail"] = (
                args if isinstance(args, str) else str(args)
            )  # hacky if args is passed as detail
        elif msg_type == "done":
            msg["summary"] = content_or_tool
        elif msg_type == "error":
            msg["message"] = content_or_tool

        if self.emit_callback:
            if asyncio.iscoroutinefunction(self.emit_callback):
                await self.emit_callback(msg)
            else:
                self.emit_callback(msg)
        else:
            logger.info(f"EMIT: {msg}")
