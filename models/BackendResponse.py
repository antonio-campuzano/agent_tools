from pydantic import BaseModel
from typing import Any, Optional

class BackendResponse(BaseModel):
    success: bool
    message: str
    entity : str
    data: Optional[Any] = None
    error: Optional[str] = ""
