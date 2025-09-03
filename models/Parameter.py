from pydantic import BaseModel


class Parameter(BaseModel):
    type: str
    field:str
    value: str
