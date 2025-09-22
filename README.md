# LLM Agents Framework – Developer Guide

This repository hosts a small framework for building task‑oriented agents ("agents") that execute structured actions and return typed results to a conversation orchestrator.

This guide shows you how to implement a new agent, using `DummyAgent` as the reference implementation.

## Project layout (key files)

```
LLM/
  agents/
    DummyAgent/
      DummyAgent.py                # Example agent implementation
      dummy_agent_prompt.py        # System prompt with Available Functions and rules
    CmdOpsAgent/
    GitOpsAgent/
    BetaAgent/
  models/
    AgentBase.py                   # Base class contract for all agents
    Action.py                      # Action(name, parameters)
    Parameter.py                   # Parameter(field, value)
    BackendResponse.py             # BackendResponse(success, entity, message, data)
    Response.py, ConversationState.py, SessionMemory.py
  ConversationManager.py          # Orchestrates LLM I/O, executes agent actions
  main.py                         # Entrypoint; selects the agent to run
```

## Configure your API key (do not commit secrets)

- `main.py` reads the API key from environment variable `LLM_API_KEY`. You must create a local `.env` file yourself and paste your key there.
- Steps:
  1) Create a file named `.env` in the project root (same folder as `main.py`).
  2) Paste your key in this exact format (no quotes):
     `LLM_API_KEY=YOUR_REAL_KEY`
  3) Ensure `.env` is in `.gitignore` so it is never committed.

## Getting API key

### Gemini (currently the only one supported)

1. Go to Google AI Studio: [Google AI Studio](https://aistudio.google.com/prompts/new_chat)
2. Click "Get API Key".
3. Create an API key and copy it.
4. Paste it into your local `.env` file as:
   `LLM_API_KEY=YOUR_REAL_KEY`

## Choosing a Gemini model (performance vs cost)

- Reference: Gemini model variations and guidance: [Gemini models – model variations](https://ai.google.dev/gemini-api/docs/models#model-variations)
- Which model to use:
  - gemini-2.5-flash: Great price/performance; good default for general tasks with adaptive thinking.
  - gemini-2.5-flash-lite: Most cost‑efficient, lowest latency; use for high‑throughput/simple tasks.
  - gemini-2.0-flash: Strong realtime streaming and speed; good for next‑gen features when 2.5 is not needed.
  - gemini-2.0-flash-lite: Most cost-effective and lowest latency option in the 2.0 family. Recommended for development or high-throughput scenarios. If your tasks are too complex for this model, switch to gemini-2.0-flash for better capability.
- Where to set the model in this repo:
  - See `ConversationManager.send_message()` where the model is set when generating content. Update the `model` argument there (e.g., `gemini-2.5-flash` ↔ `gemini-2.5-pro` or `gemini-2.0-flash`). Choose based on your latency/cost vs quality needs documented above.

## How the system works (high level)

- The LLM generates a structured `Response` that contains zero or more `Action` objects.
- `ConversationManager` forwards each `Action` to the selected agent’s `execute_action(...)`.
- The agent performs the work (real or mocked) and returns a `BackendResponse` with `success`, `entity`, `message`, and `data`.
- On success with data, `ConversationManager` stores the entity in `SessionMemory` for later grounding.
- The prompt for each agent lists its "Available Functions" and usage rules; the model decides when to call them.

## Implementing a new agent (step‑by‑step)

1) Create your agent folder
- Create `agents/MyNewAgent/` with two files:
  - `MyNewAgent.py`
  - `my_new_agent_prompt.py`

2) Author the system prompt
- In `my_new_agent_prompt.py`, define a multi‑line string `MY_NEW_AGENT_PROMPT` that:
  - Describes the agent’s mission and response style.
  - Lists "Available Functions" (your actions) with short descriptions and parameters.
  - Includes behavioral rules (e.g., always call `read_user_information` first; call `get_today_date` when giving concrete times).

Example items to include under Available Functions (follow the DummyAgent style):
- `read_user_information`
- `write_user_information(new_information: str)`
- Domain‑specific actions (e.g., `get_user_weekly_schedule`, `get_today_date`).

3) Implement the agent class
- In `MyNewAgent.py`:
  - Subclass `AgentBase`.
  - Implement `system_prompt` to return `MY_NEW_AGENT_PROMPT`.
  - Implement `stream_output(self, action, output_type, data)` if you want live streaming of subprocess or long‑running output.
  - Implement `execute_action(self, action: Action, output_callback=None) -> BackendResponse` and route on `action.name`.

Skeleton:
```python
from models.AgentBase import AgentBase
from models.Action import Action
from models.BackendResponse import BackendResponse
from agents.MyNewAgent.my_new_agent_prompt import MY_NEW_AGENT_PROMPT

class MyNewAgent(AgentBase):
    @property
    def system_prompt(self) -> str:
        return MY_NEW_AGENT_PROMPT

    def stream_output(self, action, output_type, data):
        print(f"[AGENT OUTPUT] ({output_type}){data}")

    # Example helper actions for demonstration only
    def _action_ping(self) -> BackendResponse:
        print("ExecutingAction: Ping")
        return BackendResponse(success=True, entity="system", message="Ping executed", data={})

    def execute_action(self, action: Action, output_callback=None) -> BackendResponse:
        name = action.name
        params = {p.field: p.value for p in (action.parameters or [])}

        if name == "Ping":
            return self._action_ping()
        else:
            return BackendResponse(success=False, entity="system", message=f"Unknown action: {name}", data={})
```

4) Return typed results with BackendResponse
- Always return a `BackendResponse` with:
  - `success: bool`
  - `entity: str` – a short noun describing the entity type (e.g., `UserSchedule`, `DateTime`, `UserInformation`).
  - `message: str` – short human‑readable summary. Agent may use this to take actions
  - `data: dict|None` – your payload. Use predictable shapes so the LLM can learn from examples.

5) Mock realistically first
- For prototyping, mirror known external API shapes. `DummyAgent` demonstrates a Teams/Microsoft Graph–like schedule response with fields like `value`, `@odata.count`, `start/end.dateTime`, `timeZone`, `organizer`, `attendees`, etc.
- Provide deterministic keys and consistent types. Avoid leaking internal errors in `message` unless helpful.

6) Add helpful utilities
- Provide small helpers used by actions, e.g.:
  - `get_today_date()` – returns local date/time with timezone (`iso`, `date`, `time`, `timeZone`, `weekday`, `isoWeek`, `unix`).
  - `_mock_graph_events_for_week(...)` – returns a list of events shaped like Microsoft Graph.
- Keep helpers private where appropriate and call them from `execute_action`.

7) Register and run your agent
- In `main.py`, select your agent:
```python
from agents.MyNewAgent.MyNewAgent import MyNewAgent
# agent = MyNewAgent()
```
- Run the app and converse; the LLM will propose actions based on your prompt’s "Available Functions".

8) Persist user context (optional but recommended)
- Use the included `read_user_information` / `write_user_information` pattern to remember user facts that improve future answers.
