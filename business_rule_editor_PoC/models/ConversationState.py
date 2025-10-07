from enum import Enum


class ConversationState(Enum):
    ANALYZING = "analyzing"
    RETRIEVING_USER_DATA = "retrieving_user_data"
    WAITING_CONFIRMATION = "waiting_confirmation" 
    EXECUTING_ACTIONS = "executing_actions"
    PROCESSING_RESULTS = "processing_results"    
    RETRIEVE_CONVERSATION_DATA = "retrieve_conversation_data"
