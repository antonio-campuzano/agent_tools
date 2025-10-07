import json
import os
from pathlib import Path
import subprocess

import numpy as np
from colorama import Fore, Style

from business_rule_editor_PoC.agents.bre_agent_prompt_v1 import BRE_AGENT_PROMPT_V1
from business_rule_editor_PoC.models.AgentBase import AgentBase
from business_rule_editor_PoC.models.BackendResponse import BackendResponse
from business_rule_editor_PoC.models.Action import Action
from business_rule_editor_PoC.services.FunctionService import FunctionServiceV2
from business_rule_editor_PoC.services.AttributeService import AttributeServiceV2

class BreAgent(AgentBase):
    """
    Business Rules Editor agent that helps user to build up business rules.
    """
    def __init__(self):
        self.working_directory: str | None = None
        self.function_service = FunctionServiceV2()
        self.attribute_service = AttributeServiceV2()

    @property
    def system_prompt(self) -> str:
        return BRE_AGENT_PROMPT_V1

    def stream_output(self, action, output_type, data):
        """
        Print real-time output for an action with a clear prefix and color.
        output_type: 'stdout', 'stderr', 'web', etc.
        data: the output chunk/line
        """
        print(f"[AGENT OUTPUT] ({output_type}){data}")

    CURRENT_EXPRESSION = ""
    # ---------------------------------------------------------------------
    # Public – main entry point used by the orchestrator
    # ---------------------------------------------------------------------
    def execute_action(self, action: Action, output_callback=None) -> BackendResponse: 
        """Actions execution"""
        action_name = action.name
        parameters = action.parameters

        def get_param(name: str, default: str = "Unknown") -> str:
            param = next((p for p in parameters if p.field == name), None)
            return param.value if param else default    

        if action_name == "get_functions":
            user_query = get_param("user_query", None)
            filters = get_param("filters", None)
            return self.function_service.get_functions(user_query, filters)
        elif action_name == "get_attributes":
            attr_list = self.attribute_service.get_attributes()
            return BackendResponse(
                success=True,
                entity="AvailableAttributes",
                message="Available attributes retrieved successfully.",
                data={"attributes": attr_list}
            )
            return 
        elif action_name == "propose_expression_to_user":
            plain_english = get_param("plain_english", "")
            bre_expression = get_param("bre_expression", "")
            return self.propose_expression_to_user(plain_english, bre_expression)


    def wait_confirmation_actions(self, action: Action, backend_response: BackendResponse) -> BackendResponse:
        action_name = action.name
        parameters = action.parameters

        def get_param(name: str, default: str = "Unknown") -> str:
            param = next((p for p in parameters if p.field == name), None)
            return param.value if param else default    
        
        if action_name == "propose_expression_to_user":
            plain_english = get_param("plain_english", "")
            bre_expression = get_param("bre_expression", "")
            return self.propose_expression_to_user(plain_english, bre_expression)
    
    def propose_expression_to_user(self, plain_english: str, bre_expression: str):
        message = f"Proposed BRE Expression:\n{bre_expression}\n\nPlain English Explanation:\n{plain_english}"
        return BackendResponse(
            success=True,
            entity="ProposedExpression",
            message=message,
            data={
                "plain_english": plain_english,
                "bre_expression": bre_expression
            }
        )