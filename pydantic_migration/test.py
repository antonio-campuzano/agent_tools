import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import asyncio
from openai import AsyncOpenAI

from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_migration.agents.BreAgent.bre_agent import build_bre_agent
from pydantic_migration.providers.SITProvider import LastUserSuffix, SITChatModel, SITProvider
from pydantic_migration.services.ConversationManagerServiceV2 import ConversationManagerServiceV2

SIT_API_TOKEN = os.getenv("SIT_API_TOKEN") or "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhbnRvbmlvLmNhbXB1emFub0ByaXRodW0uY29tIiwic2NvcGUiOiJhbGwiLCJleHAiOjE3ODg4NzEzMTF9.E_99lOOjOGqwFTumBTW3gykvYuxsDGbAXAoZNPdqv7M"
BASE_URL = "https://genai-api.sit.rithum.com/openai/v1"
MODEL_ID = "qwen3-8b"

async def main():
    sit = SITProvider(
    base_url=BASE_URL,
    api_key=SIT_API_TOKEN,
    no_think=True,
    )

    _base = SITChatModel(
        MODEL_ID,  
        provider=sit
    )
    
    sit_model = LastUserSuffix(
        _base,
        suffix="/no_think" if sit.no_think else None
    )

    agent = build_bre_agent(model=sit_model)

    conversation_manager = ConversationManagerServiceV2()

    messages = []  # keep conversation history
    guid = None
    print("Type 'exit' or 'quit' to end.\n")
    while True:
        user_input = input("You: ")
        if not user_input.strip() or user_input.lower() in {"exit", "quit"}:
            print("Conversation ended.")
            break
        print("Current messages:", conversation_manager.get_conversation(guid))
        if guid:
            conversation_manager.handle_followup(agent, guid, user_input)
        else:
            guid = conversation_manager.start_conversation_async(agent, user_input)
            print("GUID:", guid)




if __name__ == "__main__":
    asyncio.run(main())
