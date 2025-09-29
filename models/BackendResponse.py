from pydantic import BaseModel
from typing import Any, Optional

class BackendResponse(BaseModel):
    conversation_id: Optional[str]= None
    success: bool
    message: str
    entity : str
    data: Optional[Any] = None
    error: Optional[str] = ""
