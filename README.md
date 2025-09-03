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

Examples:
- Windows PowerShell (current session only):
```powershell
$env:LLM_API_KEY = "YOUR_REAL_KEY"
python .\main.py
```
- Windows PowerShell (persist for user profile):
```powershell
[System.Environment]::SetEnvironmentVariable("LLM_API_KEY", "YOUR_REAL_KEY", "User")
```

Tip: Never replace the placeholder in code; keep the real key only in your local environment.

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

## Action design guidelines

- Names: Use clear verb phrases in lowerCamelCase or UpperCamelCase consistently (project uses mixed; prefer lowerCamelCase for new actions, e.g., `getTodayDate`, but keep consistent with existing agents if you reuse patterns).
- Parameters: Model parameters as `Parameter(field, value)`; validate or provide sensible defaults in the agent.
- Errors: Return `success=False` with a helpful `message`; set `data` to `{}` or `None`.
- Side effects: Keep observable side effects explicit and minimal; prefer returning data over printing.

## Prompt design guidelines

- Be explicit about when to call each function.
- Include rules like:
  - "At the start of each interaction, call `read_user_information`."
  - "When giving concrete dates/times, call `get_today_date`."
  - "Never expose function names, parameters, backend responses, or conversation states to the user."
- Keep "Available Functions" short and scannable.

## Example: two useful actions to copy

- Today’s date/time (local timezone): ensures accurate temporal grounding.
- Weekly schedule (Graph/Teams‑like): realistic mock payload for calendar queries.

Your agent can implement analogous actions suited to your domain (e.g., tickets, inventory, reports) while following the same `BackendResponse` contract and prompt patterns.

## Testing your agent

- Start with happy paths; check that `ConversationManager` logs the model text and the actions the model wants to execute.
- Ensure your action handlers return `BackendResponse.success=True` and a stable `data` shape.
- Validate that subsequent turns can leverage prior `SessionMemory` entities.

## Production considerations

- Replace mocks with real service calls behind the same action names.
- Add authentication/authorization checks in the agent where needed.
- Move secrets (API keys) to environment variables; avoid hard‑coding.
- Add structured logging around action execution.

## Troubleshooting

- Unknown action: Ensure your prompt’s Available Functions match `execute_action` routing exactly.
- No actions proposed: Revisit the system prompt; be explicit about when to call functions.
- Timezone issues: Use `tzlocal` for local time with UTC fallback.
- Data not remembered: Confirm `BackendResponse.success` is True and `data` is not empty so `SessionMemory` stores it.

Happy building! If you’re adding a new agent, start by copying `DummyAgent`, rename it, trim what you don’t need, and iterate from there. 