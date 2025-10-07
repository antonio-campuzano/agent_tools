from abc import ABC, abstractmethod
from colorama import Fore, Style

from business_rule_editor_PoC.models.Action import Action
from business_rule_editor_PoC.models.BackendResponse import BackendResponse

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

    @abstractmethod
    def wait_confirmation_actions(self, action: Action, backend_response: BackendResponse) -> BackendResponse:
        """
        Abstract method to provide a confirmation message to the user.
        Each agent must decide what to display when waiting for confirmation.
        Should return a string (e.g., plain English + expression proposal) 
        or None if nothing should be shown.
        """
        pass
