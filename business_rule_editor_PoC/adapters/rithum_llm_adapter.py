import logging
import requests
import json
import re
from typing import Type
from pydantic import BaseModel, ValidationError

from business_rule_editor_PoC.adapters.llm_adapter import ILlmAdapter

logger = logging.getLogger(__name__)

class RithumLlmApiAdapter(ILlmAdapter):
    def __init__(self, api_token: str,
                 base_url_completions: str = "https://genai-api.sit.rithum.com/openai/v1/chat/completions"):
        self.base_url_completions = base_url_completions
        self.headers = {
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        }

    def normalize_messages(self, messages) -> list[dict]:
        norm_messages = []
        for m in messages:
            # Collect all parts text into one string
            content = " ".join(str(p.text) for p in m.parts if hasattr(p, "text"))

            n_message = {
                "role": str(m.role).lower(),
                "content": content.strip()
            }
            norm_messages.append(n_message)
        return norm_messages

    def complete(self, messages: list, response_model: Type[BaseModel]) -> BaseModel:
        norm_messages = self.normalize_messages(messages)

        # Append /no_think to the last user message
        if norm_messages and norm_messages[-1]["role"] == "user":
            last_content = norm_messages[-1]["content"] or ""
            norm_messages[-1]["content"] = last_content.rstrip() + " /no_think"

        body = {
            "model": "qwen3-8b",
            "messages": norm_messages,
            "max_tokens": 600,
            "temperature": 0.7,
            "top_p": 0.9
        }

        resp = requests.post(self.base_url_completions, headers=self.headers, json=body)
        if resp.status_code != 200:
            logger.error("Request failed. Status: %s, Response: %s", resp.status_code, resp.text)
            raise Exception(f"Error {resp.status_code}: {resp.text}")

        data = resp.json()
        content = data["choices"][0]["message"]["content"]

        # Extract <think> blocks
        think_blocks = re.findall(r"<think>(.*?)</think>", content, flags=re.DOTALL)
        if think_blocks:
            print("Think blocks found:")
            for block in think_blocks:
                print(block.strip())

        # Remove <think> blocks from the final content
        cleaned = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()

        # Try to parse as JSON with pydantic
        try:
            return response_model.model_validate_json(cleaned)
        except ValidationError:
            data = json.loads(cleaned)
            return response_model.model_validate(data)
