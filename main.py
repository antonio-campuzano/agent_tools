from ConversationManager import ConversationManager
import os

# Adapters

# Agents
from agents.DummyAgent.DummyAgent import DummyAgent
from agents.GitOpsAgent.GitOpsAgent import GitOpsAgent
from agents.CmdOpsAgent.CmdOpsAgent import CmdOpsAgent
from agents.BetaAgent.BetaAgent import BetaAgent
from agents.PoC_BreAgent.BreAgent import BreAgent
from models.adapters.gemini_adapter import GeminiAdapter
from models.adapters.ollama_adapter import OllamaAdapter
from models.adapters.rithum_llm_adapter import RithumLlmApiAdapter

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass


def main():
    # API key from environment variable
    API_KEY = os.getenv("LLM_API_KEY")
    RITHUM_TOKEN = os.getenv("RITHUM_TOKEN")
    # Choose the agent you want to chat with
    # agent = BetaAgent()
    # agent = CmdOpsAgent()
    # agent = DummyAgent()
    agent = BreAgent()
    adapter = RithumLlmApiAdapter(api_token=RITHUM_TOKEN)

    # === Choose LLM backend ===
    USE_OTHER_ADAPTER = False  # Set to False to use Gemini

    if USE_OTHER_ADAPTER:
        # Run with Ollama (local model, e.g., Qwen3 8B)
        #llm_adapter = OllamaAdapter(model="qwen3:8b")
        llm_adapter = RithumLlmApiAdapter(api_token=RITHUM_TOKEN)

        api_key = None
    else:
        # Run with Gemini (requires API key)
        from google import genai
        client = genai.Client(api_key=API_KEY)
        llm_adapter = GeminiAdapter(client)
        api_key = API_KEY

    # Initialize conversation manager with chosen adapter and agent
    conversation = ConversationManager(llm_adapter=llm_adapter, api_key=api_key, agent=agent)
    conversation.start_conversation()


if __name__ == "__main__":
    main()
