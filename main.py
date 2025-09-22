from ConversationManager import ConversationManager
from google import genai
from vertexai.generative_models import (
    Content,
    FunctionDeclaration,
    GenerationConfig,
    Part,
    Tool,
    ToolConfig
)
from agents.DummyAgent.DummyAgent import DummyAgent
from agents.GitOpsAgent.GitOpsAgent import GitOpsAgent
from agents.CmdOpsAgent.CmdOpsAgent import CmdOpsAgent
from agents.BetaAgent.BetaAgent import BetaAgent
import os

from agents.PoC_BreAgent.BreAgent import BreAgent
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

def main():
    # Your API key from environment variable; keep repo-safe default
    API_KEY = os.getenv("LLM_API_KEY")

    #agent = BetaAgent() # Here you call the agent you want to chat to
    #agent = CmdOpsAgent() # Here you call the agent you want to chat to
    agent = BreAgent() # Here you call the agent you want to chat to
    
    conversation = ConversationManager(API_KEY, agent)
    conversation.start_conversation()

if __name__ == "__main__":
    main()