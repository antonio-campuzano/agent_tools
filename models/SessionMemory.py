from google.genai.types import Content, Part

class SessionMemory:
    def __init__(self, system_prompt: str):
        self.messages = [
            Content(role="user", parts=[Part(text=system_prompt)])
        ]
        self.known_entities = {}
        self.current_response = None

    def add(self, role: str, content: str):
        self.messages.append(Content(role=role, parts=[Part(text=content)]))

    def add_entity(self, entity_type: str, entity_data: dict):
        self.known_entities.setdefault(entity_type, []).append(entity_data)

    def retrieve_known_entities(self,entity_type: str):
        return self.known_entities.get(entity_type)