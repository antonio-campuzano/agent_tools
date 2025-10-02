from enum import Enum

class ConversationStateV2(str, Enum):
    WAITING_CONFIRMATION = "waiting_confirmation"
    NEED_USER_CLARIFICATION = "need_user_clarification"
