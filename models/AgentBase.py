from abc import ABC, abstractmethod
from models.Action import Action
from models.BackendResponse import BackendResponse
from colorama import Fore, Style

class AgentBase(ABC):
    @property
    @abstractmethod
    def system_prompt(self) -> str:
        pass

    @abstractmethod
    def execute_action(self, action, output_callback=None):
        """
        Execute an action. If output_callback is provided, stream output in real time by calling output_callback(action, output_type, data).
        Otherwise, return output at the end.
        """
        pass

    @abstractmethod
    def stream_output(self, action, output_type, data):
        """
        Abstract method to handle real-time output for an action.
        Should be implemented by subclasses.
        """
        pass
