import os
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from agents.PoC_BreAgent.BreAgent import BreAgent
from models.adapters.rithum_llm_adapter import RithumLlmApiAdapter
from pydantic_migration.agents.BreAgent.bre_agent import build_bre_agent
from pydantic_migration.providers.SITProvider import LastUserSuffix, SITChatModel, SITProvider
from pydantic_migration.services.ConversationManagerServiceV1WithEvents import ConversationManagerServiceV1WithEvents
from pydantic_migration.services.ConversationManagerServiceV2 import ConversationManagerServiceV2
from pydantic_ai.models.gemini import GeminiModel
from pydantic_ai.providers.google_gla import GoogleGLAProvider
from pydantic_ai.models.openai import OpenAIChatModel
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Permisivo para desarrollo
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SIT_API_TOKEN = os.getenv("SIT_API_TOKEN")

SIT_API_TOKEN = os.getenv("SIT_API_TOKEN")
BASE_URL = "https://genai-api.sit.rithum.com/openai/v1"
MODEL_ID = "qwen3-8b"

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
google_model = GeminiModel(
    "gemini-2.0-flash",
    provider=GoogleGLAProvider(api_key=GEMINI_API_KEY),
)

# ---- Model registry ----
MODEL_REGISTRY = {
    "rithum-sit": build_bre_agent(model=sit_model),
    "google": build_bre_agent(model=google_model),
    # If you also want OpenAI
    # "openai": build_bre_agent(model=OpenAIChatModel("gpt-4o", api_key=os.getenv("OPENAI_API_KEY")))
}

def get_agent(model_name: str):
    if not model_name or model_name not in MODEL_REGISTRY:
        return MODEL_REGISTRY["rithum-sit"]  # default
    return MODEL_REGISTRY[model_name]

conversation_manager_v2 = ConversationManagerServiceV2()
llm_adapter = RithumLlmApiAdapter(api_token=SIT_API_TOKEN)
conversation_manager_v1 = ConversationManagerServiceV1WithEvents(llm_adapter=llm_adapter, agent=BreAgent())

class StartConversationRequest:
    def __init__(self, user_input: str):
        self.user_input = user_input


# ---- Endpoints ----
@app.post("/conversation/start")
async def start_conversation(request: Request):
    payload = await request.json()
    if "user_input" not in payload:
        return JSONResponse(content={"error": "user_input is required"}, status_code=400)

    model_name = payload.get("model", "rithum-sit")   # default sit
    agent = get_agent(model_name)

    dto = StartConversationRequest(user_input=payload["user_input"])

    # Select conversation manager based on model
    if model_name == "google":
        # V2 expects (agent, user_input)
        conversation_id = conversation_manager_v2.start_conversation_async(agent, dto.user_input)
        convo_obj = conversation_manager_v2.get_conversation_object(conversation_id)
    else:
        # Default to SIT -> V1 (signature only user_input)
        conversation_id = conversation_manager_v1.start_conversation_async(dto.user_input)
        convo_obj = conversation_manager_v1.get_conversation_object(conversation_id)
    return convo_obj


@app.post("/conversation/{conversation_id}/send_message")
async def send_message(request: Request, conversation_id: str):
    payload = await request.json()
    if "user_input" not in payload:
        return JSONResponse(content={"error": "user_input is required"}, status_code=400)

    model_name = payload.get("model", "rithum-sit")   # optional override per message
    agent = get_agent(model_name)

    dto = StartConversationRequest(user_input=payload["user_input"])
    if model_name == "google":
        try:
            await conversation_manager_v2.handle_followup(agent, conversation_id, dto.user_input)
        except ValueError:
            raise HTTPException(status_code=404, detail="Conversation not found")
        convo_obj = conversation_manager_v2.get_conversation_object(conversation_id)
    else:
        # For V1 we enqueue another async turn
        conversation_manager_v1.send_message_async(dto.user_input, conversation_id)
        convo_obj = conversation_manager_v1.get_conversation_object(conversation_id)
    return convo_obj


@app.get("/conversation/{conversation_id}/messages")
def conversation_messages(conversation_id: str):
    # Try V2 first, then V1
    if conversation_id in conversation_manager_v2._store:
        messages = conversation_manager_v2.get_conversation(conversation_id)
        if not messages:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return conversation_manager_v2.get_conversation_object(conversation_id)
    elif conversation_id in conversation_manager_v1._store:
        messages = conversation_manager_v1.get_conversation(conversation_id)
        if not messages:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return conversation_manager_v1.get_conversation_object(conversation_id)
    else:
        raise HTTPException(status_code=404, detail="Conversation not found")

@app.get("/conversation/{conversation_id}/finish")
def conversation_finish(conversation_id: str):
    # Remove conversation from whichever manager holds it
    if conversation_id in conversation_manager_v2._store:
        conversation_manager_v2.end_conversation(conversation_id)
    elif conversation_id in conversation_manager_v1._store:
        # V1 does not expose explicit end; mimic by deleting internal store entry
        conversation_manager_v1._store.pop(conversation_id, None)
    else:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"status": "ended", "conversation_id": conversation_id}


@app.get("/")
def read_root():
    return {"message": "Welcome to my FastAPI application!"}
