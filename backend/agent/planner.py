import json
import os
from typing import List, Dict, Any
from .llm import LLMClient


class Planner:
    def __init__(self, workspace_path: str, llm_client: LLMClient):
        self.workspace_path = workspace_path
        self.llm_client = llm_client
        self.plan_path = os.path.join(workspace_path, ".agent", "plan.json")

        # Ensure the .agent directory exists
        os.makedirs(os.path.dirname(self.plan_path), exist_ok=True)
        if not os.path.exists(self.plan_path):
            with open(self.plan_path, "w") as f:
                json.dump([], f)

    async def decompose(self, goal: str) -> List[str]:
        """Decomposes a high-level goal into an ordered list of tasks"""
        system_prompt = (
            "You are a penetration testing planner for a hacker agent. "
            "Decompose the user's hacking goal into a logical, ordered list of discrete tasks. "
            "Each task should be clear and actionable for an autonomous agent. "
            "Example tasks: 'Scan target for open ports', 'Identify service versions', 'Check for known CVEs in Nginx', 'Search for public exploits'."
            "Example output format: ['Task 1', 'Task 2', ...]"
        )
        user_prompt = f"Goal: {goal}\nRespond with a JSON list of tasks."

        tasks_list = await self.llm_client.call_json(system_prompt, user_prompt)
        if isinstance(tasks_list, list):
            return tasks_list
        elif isinstance(tasks_list, dict) and "tasks" in tasks_list:
            return tasks_list["tasks"]
        else:
            raise ValueError(f"Decomposition returned invalid format: {tasks_list}")

    async def save_plan(self, tasks: List[str]):
        """Writes the tasks to plan.json as objects with status"""
        plan_data = [
            {"id": i, "task": task, "status": "pending"} for i, task in enumerate(tasks)
        ]
        with open(self.plan_path, "w") as f:
            json.dump(plan_data, f, indent=2)

    async def get_plan(self) -> List[Dict[str, Any]]:
        """Returns the current plan from plan.json"""
        with open(self.plan_path, "r") as f:
            return json.load(f)

    async def tick(self, task_id: int):
        """Marks a task as completed"""
        plan = await self.get_plan()
        for t in plan:
            if t["id"] == task_id:
                t["status"] = "completed"
                break
        with open(self.plan_path, "w") as f:
            json.dump(plan, f, indent=2)

    async def replan(self, goal: str, reason: str) -> List[str]:
        """Redecomposes on dead end or bottleneck"""
        system_prompt = (
            "The agent reached a dead end during its plan. "
            "Reason: {reason}. "
            "Re-evaluate and decompose the goal based on the current situation. "
            "Respond with a JSON list of NEW tasks to address the situation and move toward the goal."
        ).format(reason=reason)

        return await self.decompose(goal)
