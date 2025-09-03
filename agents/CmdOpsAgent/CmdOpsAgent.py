import os
import subprocess
from models.AgentBase import AgentBase
from models.Action import Action
from models.BackendResponse import BackendResponse
from agents.CmdOpsAgent.cmd_ops_agent_prompt import CMD_OPS_AGENT_PROMPT

class CmdOpsAgent(AgentBase):
    def __init__(self):
        self.current_directory = os.getcwd()

    @property
    def system_prompt(self) -> str:
        return CMD_OPS_AGENT_PROMPT

    def execute_action(self, action: Action) -> BackendResponse:
        action_name = action.name
        parameters = action.parameters

        def get_param(name: str) -> str:
            param = next((p for p in parameters if p.field == name), None)
            return param.value if param else ""

        if action_name == "ListDirectory":
            directory_path = get_param("directory_path")
            full_path = os.path.abspath(os.path.join(self.current_directory, directory_path))

            if not os.path.isdir(full_path):
                return BackendResponse(
                    success=False,
                    entity="directory",
                    message=f"Directory '{directory_path}' does not exist.",
                    data=None
                )

            try:
                contents = os.listdir(full_path)
                return BackendResponse(
                    success=True,
                    entity="directory",
                    message=f"Contents of '{directory_path}':",
                    data={"contents": contents}
                )
            except Exception as e:
                return BackendResponse(
                    success=False,
                    entity="directory",
                    message=str(e),
                    data=None
                )

        elif action_name == "ChangeDirectory":
            target_directory = get_param("target_directory")
            full_path = os.path.abspath(os.path.join(self.current_directory, target_directory))

            if not os.path.isdir(full_path):
                return BackendResponse(
                    success=False,
                    entity="directory",
                    message=f"Directory '{target_directory}' does not exist.",
                    data=None
                )

            self.current_directory = full_path
            return BackendResponse(
                success=True,
                entity="directory",
                message=f"Changed directory to '{target_directory}'",
                data={"current_directory": self.current_directory}
            )

        else:
            return BackendResponse(
                success=False,
                entity="system",
                message=f"Unknown action: {action_name}",
                data=None
            )
