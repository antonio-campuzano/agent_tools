from pydantic import BaseModel

from business_rule_editor_PoC.models.Parameter import Parameter


class Action(BaseModel):
    name: str
    parameters: list[Parameter]