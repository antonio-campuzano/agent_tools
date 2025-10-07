from abc import ABC, abstractmethod
from typing import Type
from pydantic import BaseModel

class ILlmAdapter(ABC):
    @abstractmethod
    def complete(self, messages: list[dict], response_model: Type[BaseModel]) -> BaseModel:
        raise NotImplementedError("Subclasses must implement complete()")

    def complete_stream(self, messages: list[dict]):
        raise NotImplementedError("Streaming not implemented for this adapter")
