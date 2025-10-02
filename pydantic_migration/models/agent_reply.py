from __future__ import annotations
from typing import List, Optional, Union
from pydantic import BaseModel

from pydantic_migration.models.ConversationStateV2 import ConversationStateV2


class ExpressionProposal(BaseModel):
    plain_english: str
    bre_expression: str
    requires_confirmation: bool = True

class AgentReply(BaseModel):
    """Structured reply produced by the migrated agent.

    This will eventually replace models.Response once the migration completes.
    """
    text: str
    conversation_state: ConversationStateV2
    tool_return: Optional[
        Union[
            ExpressionProposal,
            #RetrievedAttributes,
        ]
    ] = None
