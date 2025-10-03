# from ConversationManager import ConversationManager
# import os

# # Adapters

# # Agents
# from agents.DummyAgent.DummyAgent import DummyAgent
# from agents.GitOpsAgent.GitOpsAgent import GitOpsAgent
# from agents.CmdOpsAgent.CmdOpsAgent import CmdOpsAgent
# from agents.BetaAgent.BetaAgent import BetaAgent
# from agents.PoC_BreAgent.BreAgent import BreAgent
# from models.adapters.gemini_adapter import GeminiAdapter
# from models.adapters.ollama_adapter import OllamaAdapter
# from models.adapters.rithum_llm_adapter import RithumLlmApiAdapter

# try:
#     from dotenv import load_dotenv
#     load_dotenv()
# except Exception:
#     pass


# def main():
#     # API key from environment variable
#     API_KEY = os.getenv("LLM_API_KEY")
#     RITHUM_TOKEN = os.getenv("RITHUM_TOKEN")
#     # Choose the agent you want to chat with
#     # agent = BetaAgent()
#     # agent = CmdOpsAgent()
#     # agent = DummyAgent()
#     agent = BreAgent()
#     adapter = RithumLlmApiAdapter(api_token=RITHUM_TOKEN)

#     # === Choose LLM backend ===
#     USE_OTHER_ADAPTER = True  # Set to False to use Gemini

#     if USE_OTHER_ADAPTER:
#         # Run with Ollama (local model, e.g., Qwen3 8B)
#         #llm_adapter = OllamaAdapter(model="qwen3:8b")
#         llm_adapter = RithumLlmApiAdapter(api_token=RITHUM_TOKEN)

#         api_key = None
#     else:
#         # Run with Gemini (requires API key)
#         from google import genai
#         client = genai.Client(api_key=API_KEY)
#         llm_adapter = GeminiAdapter(client)
#         api_key = API_KEY

#     # Initialize conversation manager with chosen adapter and agent
#     conversation = ConversationManager(llm_adapter=llm_adapter, api_key=api_key, agent=agent)
#     conversation.start_conversation()


# if __name__ == "__main__":
#     main()

import os
from pyexpat.errors import messages
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from agents.PoC_BreAgent.BreAgent import BreAgent
from models.adapters.rithum_llm_adapter import RithumLlmApiAdapter
from services.ConversationManagerService import ConversationManagerService
from fastapi.middleware.cors import CORSMiddleware

from services.ConversationManagerServiceV1WithEvents import ConversationManagerServiceV1WithEvents

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # super permisivo para desarrollo
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
SIT_API_TOKEN = os.getenv("SIT_API_TOKEN")
llm_adapter = RithumLlmApiAdapter(api_token=SIT_API_TOKEN)
conversation_manager = ConversationManagerServiceV1WithEvents(llm_adapter=llm_adapter, agent=BreAgent())

class StartConversationRequest:
    def __init__(self, user_input: str, session_id: str | None = None):
        self.user_input = user_input
        self.session_id = session_id

# ---- Serialization helpers ----
def serialize_action(action):
    return {
        "name": getattr(action, "name", None),
        "parameters": [
            {
                "field": getattr(p, "field", None),
                "value": getattr(p, "value", None),
                "type": getattr(p, "type", None)
            } for p in (getattr(action, "parameters", []) or [])
        ]
    }

def serialize_response(response):
    return {
        "text": getattr(response, "plain_english", None),
        "bre_expression": getattr(response, "bre_expression", None)
    }

@app.post("/conversation/start")
async def start_conversation(request: Request):
    payload = await request.json()
    if "user_input" not in payload:
        return JSONResponse(content={"error": "user_input is required"}, status_code=400)

    dto = StartConversationRequest(
        user_input=payload["user_input"],
    )

    resp = conversation_manager.start_conversation_async(dto.user_input)
    return {"conversation_id": resp}

@app.get("/conversation/{conversation_id}/messages")
def conversation_messages(conversation_id: str):
    try:
        messages = conversation_manager.get_conversation_object(conversation_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return messages


@app.post("/conversation/{conversation_id}/send_message")
async def conversation_messages(request: Request, conversation_id: str):
    payload = await request.json()
    if "user_input" not in payload:
        return JSONResponse(content={"error": "user_input is required"}, status_code=400)

    dto = StartConversationRequest(
        user_input=payload["user_input"],
    )
    conversation_manager.send_message_async(dto.user_input, conversation_id)
    return 200

@app.get("/conversation/{conversation_id}/finish")
def conversation_finish(conversation_id: str):
    try:
        messages = conversation_manager.memory.clear_session(conversation_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return messages


@app.get("/")
def read_root():
    return {"message": "Welcome to my FastAPI application!"}