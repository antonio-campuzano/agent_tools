import ollama

from agents.PoC_BreAgent.bre_agent_prompt import BRE_AGENT_PROMPT

resp = ollama.chat(
    model="qwen3:8b",
    messages=[
        {"role": "system", "content": BRE_AGENT_PROMPT},
        {"role": "user", "content": "If the reserve price or maximum price is lower than the bin price, use the bin price and add 10 percent. Round down the result. /no_think"}
    ]
)

print(resp['message']['content'])
