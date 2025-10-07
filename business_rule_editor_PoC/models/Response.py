
from typing import Optional
from pydantic import BaseModel

from business_rule_editor_PoC.models.ConversationState import ConversationState
from business_rule_editor_PoC.models.Action import Action


class Response(BaseModel):
    id:Optional[str]= None
    text: str
    conversation_state:ConversationState
    actions: list[Action]
