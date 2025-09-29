
from typing import Optional
from pydantic import BaseModel
from models.Action import Action
from models.ConversationState import ConversationState


class Response(BaseModel):
    id:Optional[str]= None
    text: str
    conversation_state:ConversationState
    actions: list[Action]
