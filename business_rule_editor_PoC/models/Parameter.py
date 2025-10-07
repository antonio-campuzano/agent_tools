from pydantic import BaseModel
from typing import Union

class Parameter(BaseModel):
    type: str
    field: str
    value: Union[str, list[str]]
