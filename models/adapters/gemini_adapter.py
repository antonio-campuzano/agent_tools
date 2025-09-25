# adapters/gemini_adapter.py
from typing import Type
from pydantic import BaseModel
from models.adapters.llm_adapter import ILlmAdapter

class GeminiAdapter(ILlmAdapter):
    def __init__(self, client, model: str = "gemini-2.0-flash"):
        self.client = client
        self.model = model

    def complete(self, messages: list[dict], response_model: Type[BaseModel]) -> BaseModel:
        resp = self.client.models.generate_content(
            model=self.model,
            contents=messages,
            config={
                "response_mime_type": "application/json",
                "response_schema": response_model,
            },
        )
        return resp.parsed
