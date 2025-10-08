from google.genai.types import Content, Part

class SessionMemoryV2:
    def __init__(self):
        self.chat_sessions = {}

    def start_session(self, conversation_id: str, system_prompt: str):
        if conversation_id not in self.chat_sessions:
            self.chat_sessions[conversation_id] = Session()
            self.chat_sessions[conversation_id].messages.append(Content(role="user", parts=[Part(text=system_prompt)]))

    def add(self, role: str, conversation_id: str, content: str):
        self.chat_sessions[conversation_id].messages.append(Content(role=role, parts=[Part(text=content)]))

    def add_entity(self, entity_type: str, conversation_id: str,entity_data: dict):
        self.chat_sessions[conversation_id].known_entities.setdefault(entity_type, []).append(entity_data)

    def retrieve_known_entities(self,conversation_id: str,entity_type: str):
        return self.chat_sessions[conversation_id].known_entities.get(entity_type)

    def set_session_response(self, conversation_id: str, response):
        self.chat_sessions[conversation_id].responses.append(response)

    def get_session_last_response(self, conversation_id: str):
        return self.chat_sessions[conversation_id].responses[-1] if self.chat_sessions[conversation_id].responses else None
    
    def get_session_responses(self, conversation_id: str):
        return self.chat_sessions[conversation_id].responses if self.chat_sessions[conversation_id].responses else []

    def get_session_messages(self, conversation_id: str):
        return self.chat_sessions[conversation_id].messages

    def clear_session(self, conversation_id: str):
        del self.chat_sessions[conversation_id]
        

    def update_system_prompt(self, conversation_id: str, new_prompt: str):
        """
        Replace the stored system prompt (first message) for a given conversation.
        Keeps all other messages intact.
        """
        if conversation_id not in self.chat_sessions:
            raise ValueError(f"Conversation {conversation_id} not found")

        session = self.chat_sessions[conversation_id]
        if not session.messages:
            raise ValueError(f"No messages found in conversation {conversation_id}")

        # Assume first message is always the system prompt
        session.messages[0].parts[0].text = new_prompt


    def get_system_prompt(self, conversation_id: str) -> str:
        """
        Retrieve the current system prompt (first message text) for a given conversation.
        """
        if conversation_id not in self.chat_sessions:
            raise ValueError(f"Conversation {conversation_id} not found")

        session = self.chat_sessions[conversation_id]
        if not session.messages:
            return ""

        return session.messages[0].parts[0].text

class Session:
    def __init__(self):
        self.messages = []
        self.responses = []
        self.known_entities = {}
        self.current_response = None