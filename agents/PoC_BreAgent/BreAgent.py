import json
import os
from pathlib import Path
import subprocess
from agents.PoC_BreAgent.bre_agent_prompt import BRE_AGENT_PROMPT
from agents.PoC_BreAgent.test import extract_valid_attributes
from models.AgentBase import AgentBase
from models.Action import Action
from models.BackendResponse import BackendResponse
from colorama import Fore, Style
import random
import datetime
import datetime
import tzlocal

class BreAgent(AgentBase):
    """
    Business Rules Editor agent that helps user to build up business rules.
    """
    def __init__(self):
        self.working_directory: str | None = None

    @property
    def system_prompt(self) -> str:
        return BRE_AGENT_PROMPT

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
            filters = get_param("filters", None)
            return self.get_functions(filters)
        elif action_name == "get_attributes":
            return self.get_attributes()
        elif action_name == "get_current_expression":
            return self.get_current_expression()
        elif action_name == "set_current_expression":
            new_expression = get_param("new_expression", "")
            return self.set_current_expression(new_expression)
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
    def get_current_expression(self):
        return BackendResponse(
            success=True,
            entity="CurrentExpression",
            message="Current BRE expression retrieved successfully.",
            data={self.CURRENT_EXPRESSION}
        )
    def set_current_expression(self, new_expression: str):
        self.CURRENT_EXPRESSION = new_expression
        return BackendResponse(
            success=True,
            entity="CurrentExpression",
            message="Current BRE expression set successfully.",
            data={self.CURRENT_EXPRESSION}
        )
    def get_attributes(self):
        data = [
            {
                "Name": "Item Title",
                "CleanedName": "ITEMTITLE",
                "Description": "Inventory Details",
                "FieldSources": 0
            },
            {
                "Name": "SKU",
                "CleanedName": "ITEMSKU",
                "Description": "Inventory Details",
                "FieldSources": 0
            },
            {
                "Name": "Maximum Price",
                "CleanedName": "ITEMMAXPRICE",
                "Description": "Pricing Info",
                "FieldSources": 0
            },
            {
                "Name": "Auction Description",
                "CleanedName": "ITEMDESCRIPTION",
                "Description": "Store Info",
                "FieldSources": 0
            }, 
            {
                "Name": "Reserve Price",
                "CleanedName": "ITEMRESERVEPRICE",
                "Description": "Pricing Info",
                "FieldSources": 0
            },
            {
                "Name": "Buy-It-Now Price",
                "CleanedName": "ITEMBINPRICE",
                "Description": "Pricing Info",
                "FieldSources": 0
            },
            {
                "Name": "Is a Parent Item",
                "CleanedName": "ISPARENT",
                "Description": "Relationship Types",
                "FieldSources": 0
            },
            {
                "Name": "SHOPIFYPRODUCTURL",
                "CleanedName": "SHOPIFYPRODUCTURL",
                "Description": "Other Attributes",
                "FieldSources": 0
            },
            {
                "Name": "SHOPIFYPRODUCTID",
                "CleanedName": "SHOPIFYPRODUCTID",
                "Description": "Other Attributes",
                "FieldSources": 0
            },
            {
                "Name": "Relationship Name",
                "CleanedName": "RELATIONSHIPNAME",
                "Description": "Relationship Types",
                "FieldSources": 0
            },
            {
                "Name": "Diameter",
                "CleanedName": "DIAMETER",
                "Attributes": "Accessories, Anklets, Body Jewelry, Bracelets, Charms, Cufflinks, Default, Display, Earrings, Jewelry Sets, Necklaces Pendants, Pins Brooches, Rings, Test Classification, Tiara, Watches",
                "FieldSources": 8
            },
            {
                "Name": "COLOR",
                "CleanedName": "COLOR",
                "Description": "Other Attributes",
                "FieldSources": 0
            },
            {
                "Name": "METALTYPE",
                "CleanedName": "METALTYPE",
                "Description": "Other Attributes",
                "FieldSources": 0
            },
            {
                "Name": "GEMTYPE1",
                "CleanedName": "GEMTYPE1",
                "Description": "Other Attributes",
                "FieldSources": 0
            },
            {
                "Name": "STYLENAME1",
                "CleanedName": "STYLENAME1",
                "Description": "Other Attributes",
                "FieldSources": 0
            },
            {
                "Name": "Image URL 2",
                "CleanedName": "ITEMIMAGEURL2",
                "Description": "Images",
                    "FieldSources": 0
            },
            {
                "Name": "SHOPIFYTITLE",
                "CleanedName": "SHOPIFYTITLE",
                "Description": "Other Attributes",
                "FieldSources": 0
            }, 
            {
                "Name": "Update Date",
                "CleanedName": "ITEMLASTUPDATEDATEGMT",
                "Description": "Inventory Details",
                "FieldSources": 0
            }
        ]
        return BackendResponse(
            success=True,
            entity="AvailableAttributes",
            message="Available attributes retrieved successfully.",
            data=data#extract_valid_attributes()
        )

    def get_functions(self,filters: str | None = None):
        # Load functions fresh each call
        # Maybe do this once
        base_dir = os.path.dirname(os.path.abspath(__file__))
        functions_file = os.path.join(base_dir, "functions_lib.json")
        with open(functions_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        if filters:
            filters = [f.strip().lower() for f in filters.split(",")]
            data = [
                fn for fn in data
                if "Filters" in fn and any(tag.lower() in filters for tag in fn["Filters"])
            ]

        print("Filtered functions count:", len(data))
        return BackendResponse(
            success=True,
            entity="AvailableFunctions",
            message="Available functions retrieved successfully.",
            data=data
        )
