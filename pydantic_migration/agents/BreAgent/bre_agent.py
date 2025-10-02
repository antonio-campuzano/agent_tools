from __future__ import annotations
from dataclasses import dataclass
import json
import os
from typing import Callable, List

from pydantic import BaseModel
from pydantic_ai import Agent, RunContext

from pydantic_migration.agents.BreAgent.bre_agent_prompt import BRE_AGENT_PROMPT
from pydantic_migration.models.agent_reply import AgentReply
from pydantic_migration.services.AttributeService import AttributeServiceV2
from pydantic_migration.services.FunctionService import FunctionServiceV2

# ---- Bring your existing pieces ----
# - BRE_AGENT_PROMPT: from your current BRE agent
# - FunctionService: your get_functions retrieval service

base_dir = os.path.dirname(os.path.abspath(__file__))
fields_file = os.path.join(base_dir, "functions_lib.json")

# load filters dynamically
with open(fields_file, "r", encoding="utf-8") as f:
    functions = json.load(f)

filters_text = ", ".join(
    f'"{flt}"'
    for flt in sorted({flt for fn in functions for flt in fn.get("Filters", [])})
)

# ===== Typed outputs =====
class ProposedExpression(BaseModel):
    plain_english: str
    bre_expression: str


# ===== Dependencies injected into tools =====
@dataclass
class Deps:
    function_service: FunctionServiceV2
    attribute_service: AttributeServiceV2


# ===== Factory to build the PydanticAI Agent (model-agnostic) =====
def build_bre_agent(model):
    """
    Create a PydanticAI Agent for the BRE with your prompt and tools.
    `model` can be any PydanticAI-compatible backend (OpenAI/Gemini/Custom...).
    """
    agent = Agent(
        model=model,
        instructions=BRE_AGENT_PROMPT,
        output_type=AgentReply,   
        deps_type=Deps,
        name="BRE-Agent",
    )

    # ---- Tools ----
    @agent.tool
    def get_functions(ctx: RunContext[Deps], reasoning: str, user_query: str, filters: List[str]) -> str:
        """
        Use this tool to filter all available functions that can be applied to business rules.  
        Parameters:
        - reasoning:
            The agent's internal reasoning about why it needs to call this tool and why specific filters are chosen.
        - user_query:  
            The exact raw text of the user’s request, with no modification, rephrasing, or summarization.  
            Preserve the wording exactly as the user entered it.  
            This text will be used for semantic retrieval of relevant functions, so accuracy depends on fidelity.  
        - filters:  
            A list of one or more filters to narrow down the available functions.  
            Valid filters include (non-exhaustive list):  
                "math", "compare", "round", "precision", "number", "numeric", "convert", "cast", "validate", "aggregate",  
                "logic", "boolean", "if", "condition", "case", "select", "multiple", "not", "null",  
                "string", "concat", "join", "split", "merge", "combine", "append",  
                "search", "contains", "prefix", "suffix", "substring", "length", "word-boundary", "extract",  
                "replace", "trim", "clean", "unique", "sort",  
                "transform", "case", "to-upper", "to-lower", "translit", "sanitize", "encode", "specialchar",  
                "date", "time", "current", "relative", "difference", "format", "parse",  
                "currency", "money", "price", "fx",  
                "list", "lookup", "tags-labels", "dedup",  
                "regex", "pattern",  
                "context", "context-read", "context-write", "attribute", "parent", "children", "iterate", "category", "url-html", "tracking",  
                "ads", "bid", "promotion",  
                "inventory", "dc-quantity", "vendor-cost",  
                "advanced", "eval"
        """
        return FunctionServiceV2().get_functions(user_query, filters)
    
    @agent.tool
    def get_attributes(ctx: RunContext[Deps],reasoning: str) -> list[dict]:
        """Return all available attributes (Name, CleanedName, ...).
            Parameters:
            - reasoning:
                The agent's internal reasoning about why it needs to call this tool and why specific filters are chosen.
            """
        return AttributeServiceV2().get_attributes()

    @agent.tool
    def propose_expression_to_user(ctx: RunContext[Deps], plain_english: str, bre_expression: str) -> ProposedExpression:
        """Present a BRE expression to the user for approval, returning a typed payload."""
        return ProposedExpression(plain_english=plain_english, bre_expression=bre_expression)

    return agent
