from pydantic import BaseModel
from models.Parameter import Parameter


class Action(BaseModel):
    name: str
    parameters: list[Parameter]