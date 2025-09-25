# adapters/ollama_adapter.py

import json, ollama
from typing import Type, Iterator
from pydantic import BaseModel, ValidationError
from models.adapters.llm_adapter import ILlmAdapter
import re

class OllamaAdapter(ILlmAdapter):
    def __init__(self, model: str = "qwen3:8b"):
        self.model = model

    def normalize_messages(self,messages):
        norm_messages = []
        for m in messages:
            if isinstance(m, dict):
                role = m.get("role", "user")
                content = m.get("content", "") or ""
                norm_messages.append({"role": role, "content": str(content)})
            else:
                # Vertex Content object
                role = getattr(m, "role", None)
                if role == "model":
                    role = "assistant"
                elif role is None:
                    role = "user"

                parts = getattr(m, "parts", [])
                if parts and hasattr(parts[0], "text"):
                    content = " ".join(
                        p.text for p in parts if hasattr(p, "text") and p.text
                    )
                else:
                    content = getattr(m, "content", "") or ""

                norm_messages.append({"role": role, "content": str(content)})
        return norm_messages



    def complete(self, messages: list, response_model: Type[BaseModel]) -> BaseModel:
        norm_messages = self.normalize_messages(messages)

        # Append /no_think safely
        if norm_messages and norm_messages[-1]["role"] == "user":
            last_content = norm_messages[-1]["content"] or ""
            norm_messages[-1]["content"] = last_content.rstrip() #+ " /no_think"

        raw = ollama.chat(model=self.model, messages=norm_messages)
        content = raw["message"]["content"]

        # Extract <think> blocks (if any)
        think_blocks = re.findall(r"<think>(.*?)</think>", content, flags=re.DOTALL)
        think_content = [block.strip() for block in think_blocks]
        if think_content:
            print("Think blocks found:")
            for block in think_content:
                print(block)
        # Remove <think> blocks from the main content
        cleaned = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()

        try:
            return response_model.model_validate_json(cleaned)
        except ValidationError:
            data = json.loads(cleaned)
            return response_model.model_validate(data)




    def complete_stream(self, messages: list[dict]) -> Iterator[str]:
        resp = ollama.chat(model=self.model, messages=messages, stream=True)
        for chunk in resp:
            yield chunk["message"]["content"]
