import os
import re
import json
import logging
from typing import List, Dict, Any
from openai import AsyncOpenAI
from config import settings

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self, api_key: str = None):
        if not api_key:
            api_key = os.getenv("CEREBRAS_API_KEY")

        self.client = AsyncOpenAI(
            api_key=api_key, base_url="https://api.cerebras.ai/v1"
        )
        self.model = "gpt-oss-120b"

    async def call(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str = None,
        max_tokens: int = 4096,
    ) -> str:
        """Call Cerebras API for a response"""
        if model is None:
            model = self.model

        response = await self.client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content

    async def call_json(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str = None,
    ) -> Dict[str, Any]:
        """Call Cerebras API and parse the JSON response"""
        system_with_json_hint = (
            system_prompt + "\nYou MUST return ONLY a valid JSON object. No other text."
        )
        response_text = await self.call(system_with_json_hint, user_prompt, model=model)

        print(f"RAW RESPONSE: {response_text}", flush=True)

        # Log raw response for debugging
        logger.info(f"Raw LLM response: {response_text}")

        # Strip markdown code blocks if present
        response_text = response_text.strip()
        if response_text.startswith("```"):
            response_text = re.sub(r"```(?:json)?\n?", "", response_text).strip()
            response_text = response_text.rstrip("`").strip()

        # Extract JSON object if there's surrounding text
        match = re.search(r"\{.*\}", response_text, re.DOTALL)
        if match:
            response_text = match.group(0)

        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            return {"thought": response_text, "tool_call": None, "done": response_text}
