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

def main():
    # Your API key
    API_KEY = "AIzaSyDwX3m9FQlOS-bXU_vA83TaQCYRoypclq0"

    #agent = BetaAgent() # Here you call the agent you want to chat to
    #agent = CmdOpsAgent() # Here you call the agent you want to chat to
    agent = DummyAgent() # Here you call the agent you want to chat to

    conversation = ConversationManager(API_KEY, agent)
    conversation.start_conversation()
    # set workdir to C:\CADev\complete
if __name__ == "__main__":
    main()