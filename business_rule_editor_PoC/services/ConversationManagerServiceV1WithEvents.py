
import uuid
import logging
from typing import List, Optional
from colorama import Fore, Style
import threading
import queue

from business_rule_editor_PoC.models.AgentBase import AgentBase
from business_rule_editor_PoC.models.SessionMemoryV2 import SessionMemoryV2
from business_rule_editor_PoC.models.Action import Action
from business_rule_editor_PoC.models.Response import Response
from business_rule_editor_PoC.models.BackendResponse import BackendResponse
from business_rule_editor_PoC.models.ConversationState import ConversationState
from business_rule_editor_PoC.utils.backend_context_merge import BackendContextMergeService
from business_rule_editor_PoC.utils.bre_expression_normalizer import BreExpressionNormalizer
from business_rule_editor_PoC.services.AttributeService import AttributeServiceV2
from .BaseConversationManagerService import BaseConversationManagerService

class ConversationManagerServiceV1WithEvents(BaseConversationManagerService):
    """
    V1 with event tracking compatible with V2 (same OUTPUT structure).
    Key rules:
      - Visible state: "processing" until it changes to "waiting_confirmation".
      - Event order: user -> tool_call(get_functions) -> tool_call(get_attributes)
                          -> tool_call(propose_expression_to_user) -> state_update(waiting_confirmation)
                          -> proposal_update -> assistant(final).
      - No tool_result added to events.
      - Internal messages ("This is not the user...") do NOT generate user events.
      - NO content invention: only structure normalization (e.g., filters as list).
    """

    def __init__(self, llm_adapter, agent: AgentBase, logger: Optional[logging.Logger] = None):
        super().__init__(logger=logger, default_initial_state="processing")
        self.memory = SessionMemoryV2()
        self.agent = agent
        self.llm = llm_adapter

        # --- Async infrastructure ---
        self._task_queue = queue.Queue()
        self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker_thread.start()

    # ----------------- Event helpers -----------------

    def _canonical_state(self, new_state: Optional[str]) -> Optional[str]:
        if not new_state:
            return None
        s = str(new_state).lower()
        if "waiting_confirmation" in s:
            return "waiting_confirmation"
        if "error" in s:
            return "error"
        # any other (retrieving_user_data, executing_actions, etc.) shows as processing
        return "processing"

    def update_state(self, guid: str, new_state: Optional[str], *, emit_event: bool = True):
        self._ensure(guid)
        canon = self._canonical_state(new_state)
        if canon is None:
            return
        prev = self._store[guid]["state"]
        self._store[guid]["state"] = canon
        # Only emit state_update for waiting_confirmation and error
        if emit_event and canon in ("waiting_confirmation", "error") and canon != prev:
            self.add_event(guid, {"type": "state_update", "state": canon})

    # update_proposal / retrieval inherited from base

    # ----------------- Structural normalization -----------------
    def _is_internal_backend_message(self, text: str) -> bool:
        return text.strip().startswith("This is not the user.")

    def _normalize_tool_call_args(self, action: Action) -> dict:
        """
        Maps Action.parameters -> args dict without inventing content.
        - Converts filters "a,b,c" -> ["a","b","c"]
        - Ensures basic types (string for bre_expression if it arrives as non-string)
        - Passes through reasoning, user_query, etc. only if they come in the action parameters
        """
        args: dict = {}
        if action.parameters:
            for p in action.parameters:
                field = p.field
                val = p.value
                if field == "filters":
                    if isinstance(val, str):
                        args[field] = [x.strip() for x in val.split(",") if x.strip()]
                    elif isinstance(val, list):
                        args[field] = [str(x).strip() for x in val if str(x).strip()]
                    else:
                        # If it arrives as another type, try to wrap it
                        args[field] = [str(val)]
                elif field == "bre_expression":
                    args[field] = val if isinstance(val, str) else str(val)
                else:
                    args[field] = val
        return args

    # ----------------- V1 methods with events -----------------
    def print_actions(self, actions, conversation_id: str):
        print(f"{Fore.YELLOW}[DEBUG] State:{self.memory.get_session_last_response(conversation_id).conversation_state}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}[DEBUG] Actions:{Style.RESET_ALL}")
        if not actions:
            print(f"{Fore.RED}  No actions.{Style.RESET_ALL}")
            return
        for idx, action in enumerate(actions, start=1):
            print(f"  {Fore.CYAN}→ Action {idx}:{Style.RESET_ALL} {action.name}")
            if action.parameters:
                for param in action.parameters:
                    print(f"     {Fore.GREEN}• {param.field}{Style.RESET_ALL} = {param.value} ({param.type})")
            else:
                print(f"     {Fore.MAGENTA}(No params){Style.RESET_ALL}")

    def send_message(self, user_input: str, conversation_id: str):
        """LLM turn. Adds user event unless it's internal. Doesn't add assistant here."""
        self._ensure(conversation_id)

        # Visible state remains "processing" here
        if not self._is_internal_backend_message(user_input):
            self.memory.add("user", conversation_id, user_input)
            self.add_event(conversation_id, {"type": "user", "text": user_input})
        else:
            # Add to memory for LLM context, but NOT to events
            self.memory.add("user", conversation_id, user_input)

        messages = self.memory.get_session_messages(conversation_id)
        response = self.llm.complete(messages, response_model=Response)

        # Post Processing: Normalize BRE expressions in propose_expression_to_user actions
        for action in response.actions:
           if action.name == "propose_expression_to_user":
            # Find the 'bre_expression' parameter object
            bre_param = next((p for p in action.parameters if p.field == "bre_expression"), None)
            if bre_param and isinstance(bre_param.value, str):
                # Normalize its value (safe and simple version)
                bre_param.value = BreExpressionNormalizer.normalize(bre_param.value)

        # Turn identifier
        r_guid = str(uuid.uuid4())
        response.id = r_guid
        self.memory.set_session_response(conversation_id, response)
        self.memory.add("model", conversation_id, response.text)

        # Register tool_calls (no assistant yet)
        if response.actions:
            for action in response.actions:
                args = self._normalize_tool_call_args(action)
                self.add_event(conversation_id, {
                    "type": "tool_call",
                    "tool": action.name,
                    "args": args
                })

        # Normalize visible state but don't emit event yet
        self.update_state(conversation_id, response.conversation_state, emit_event=False)
        self.print_actions(response.actions, conversation_id)
        return response

    def action_is_allowed(self):
        return True

    def execute_action(self, conversation_id: str, action: Action) -> BackendResponse:
        # Execute the tool, but DO NOT register tool_result in events (to match V2)
        result = self.agent.execute_action(action, output_callback=self.agent.stream_output)
        if result.success and result.data:
            self.memory.add_entity(result.entity, conversation_id, result.data)
        return result

    def retrieve_user_data(self, conversation_id: str):
        action_results = []
        response = self.memory.get_session_last_response(conversation_id)
        for action in response.actions:
            if not self.action_is_allowed():
                continue
            action_result = self.execute_action(conversation_id, action)
            action_results.append(
                {
                    "action_executed": action.name,
                    "action_result": action_result.success,
                    "data": action_result.data
                }
            )
        return action_results

    def execute_user_requested_actions(self, conversation_id: str):
        action_results = []
        response = self.memory.get_session_last_response(conversation_id)
        for action in response.actions:
            if not self.action_is_allowed():
                continue
            action_result = self.execute_action(conversation_id, action)
            action_results.append(
                {
                    "action_executed": action.name,
                    "action_result": action_result.success,
                    "data": action_result.data
                }
            )
        return action_results

    def retrieve_conversation_data(self, conversation_id: str):
        action_results = []
        response = self.memory.get_session_last_response(conversation_id)
        for action in response.actions:
            if not self.action_is_allowed():
                continue
            param = next((p for p in action.parameters if p.field == "entity_name"), None)
            action_result = self.memory.retrieve_known_entities(conversation_id, param.value)
            action_results.append(action_result)
        return action_results

    def apply_actions(self, conversation_id: str):
        response = self.memory.get_session_last_response(conversation_id)
        conversation_state = response.conversation_state

        # Keep visible state as "processing" here (don't emit events)
        if conversation_state == ConversationState.RETRIEVING_USER_DATA:
            user_data_result = self.retrieve_user_data(conversation_id)
            if len(user_data_result) > 0:
                existing_prompt = self.memory.get_system_prompt(conversation_id)
                merged_prompt = existing_prompt

                for entry in user_data_result:
                    if entry.get("action_result") and isinstance(entry.get("data"), str):
                        merged_prompt = BackendContextMergeService.merge_backend_context(
                            merged_prompt,
                            entry["data"]
                        )

                self.memory.update_system_prompt(conversation_id, merged_prompt)
                self.send_message(
                    "Context updated with the latest <BACKEND_CONTEXT>. Run the capability check now: list the minimal functions and attributes needed for the last user request. If all are present in <FUNCTIONS_SUMMARY> and <ATTRIBUTES_SUMMARY>, do NOT call get_functions or get_attributes. Immediately build the BRE expression and call propose_expression_to_user with conversation_state=\"waiting_confirmation\". Only if a required function or attribute is missing, call get_functions/get_attributes with precise filters to fetch the missing items.",
                    conversation_id
                )

        elif conversation_state == ConversationState.EXECUTING_ACTIONS:
            user_requested_action_results = self.execute_user_requested_actions(conversation_id)
            if len(user_requested_action_results) > 0:
                # Feedback to LLM, but WITHOUT user event
                self.send_message(
                    f"This is not the user. This is a backend response for you to have more context : \n {user_requested_action_results}",
                    conversation_id
                )

        elif conversation_state == ConversationState.RETRIEVE_CONVERSATION_DATA:
            conversation_data = self.retrieve_conversation_data(conversation_id)
            if len(conversation_data) > 0:
                self.send_message(
                    f"This is not the user. This is the conversation data you just requested : \n {conversation_data}",
                    conversation_id
                )

    def handle_waiting_confirmation(self, conversation_id: str):
        """
        Emits: state_update(waiting_confirmation) -> proposal_update -> assistant
        taking the proposal from the propose_expression_to_user action if available.
        Doesn't invent content; if fields are missing, only uses what's present.
        """
        response = self.memory.get_session_last_response(conversation_id)
        if not response or not response.actions:
            return

        # Locate the last propose_expression_to_user from the turn
        propose = None
        for action in response.actions:
            if action.name == "propose_expression_to_user":
                propose = action

        if not propose:
            return

        args = self._normalize_tool_call_args(propose)
        plain_english = args.get("plain_english")
        bre_expression = args.get("bre_expression")
        # # --- Validation of function usage BEFORE moving to waiting_confirmation ---
        # if isinstance(bre_expression, str) and bre_expression.strip():
        #     try:
        #         used_functions = BreFunctionExtractor.extract_functions(bre_expression)
        #         allowed = { (fn.get("Name") or "").upper() for fn in self.agent.function_service.functions }
        #         unknown = sorted({f for f in used_functions if f and f not in allowed})
        #     except Exception as e:
        #         unknown = []
        #         logging.exception("Function validation failed: %s", e)
        #     if unknown:
        #         # Feed back to LLM (internal) requesting a corrected expression WITHOUT emitting waiting_confirmation
        #         guidance = (
        #             "This is not the user. The expression you proposed contains unknown or unsupported function names: "
        #             + ", ".join(unknown) + ". "
        #             "You MUST only use functions present in <FUNCTIONS_SUMMARY> of the current <BACKEND_CONTEXT>. "
        #             "If you truly need a missing function, first call get_functions with precise filters to retrieve it. "
        #             "Regenerate ONLY a single corrected BRE expression (no commentary) using existing functions. "
        #             "Return it again via propose_expression_to_user with conversation_state=\"waiting_confirmation\"."
        #         )
        #         # Keep state as processing and send internal corrective message
        #         self.send_message(guidance, conversation_id)
        #         return  # Do not proceed to waiting_confirmation yet

        # 1) state_update(waiting_confirmation)
        self.update_state(conversation_id, "waiting_confirmation", emit_event=True)

        # 2) proposal_update with flat structure (only with what exists)
        proposal: dict = {"requires_confirmation": True}
        if plain_english is not None:
            proposal["plain_english"] = plain_english
        if bre_expression is not None:
            proposal["bre_expression"] = bre_expression
        self.update_proposal(conversation_id, proposal)

        # 3) final assistant. If there's plain_english, we use it; if not, omit extra text.
        if plain_english:
            txt = plain_english
            if txt.lower().startswith("this expression will "):
                txt = "I will " + txt[len("This expression will "):]
            txt = txt.rstrip(".")
            txt = f"{txt}. Is that correct?"
        else:
            txt = "Is that correct?"

        self.add_event(conversation_id, {
            "type": "assistant",
            "text": txt,
            "state": "waiting_confirmation"
        })

        # Update visible state
        self._store[conversation_id]["state"] = "waiting_confirmation"

        # Return minimal BackendResponse-like for compatibility if needed
        br = BackendResponse(
            success=True,
            data=bre_expression if isinstance(bre_expression, str) else (bre_expression if bre_expression is not None else ""),
            message=plain_english if isinstance(plain_english, str) else (plain_english if plain_english is not None else ""),
            entity="active_proposal"
        )
        br.conversation_id = conversation_id
        return br

    # ----------------- Async infrastructure -----------------
    def _run_conversation_flow(self, conversation_id: str, user_input: str):
        try:
            self.send_message(user_input, conversation_id)

            while self.memory.get_session_last_response(conversation_id).conversation_state == ConversationState.RETRIEVING_USER_DATA:
                self.apply_actions(conversation_id)

            if self.memory.get_session_last_response(conversation_id).conversation_state == ConversationState.WAITING_CONFIRMATION:
                self.handle_waiting_confirmation(conversation_id)

        except Exception as ex:
            self.add_event(conversation_id, {"type": "error", "error": str(ex)})
            self.update_state(conversation_id, "error")

    def start_conversation_async(self, user_input: str) -> str:
        """
        NON-blocking: creates id and queues processing.
        Initial visible state: processing. We don't add state_update event.
        """
        conversation_id = str(uuid.uuid4())
        self._ensure(conversation_id)
        self.memory.start_session(conversation_id, self.agent.system_prompt)
        self._task_queue.put((conversation_id, user_input))
        return conversation_id

    def send_message_async(self, user_input: str, conversation_id: str) -> str:
        """Queues a message for background processing (without duplicating internal user event)."""
        user_input = f"""
        {user_input}.Based on my new query, you may fetch again some functions if you think that you need functions that there are not present in <BACKEND_CONTEXT>. **DO NOT HALUCINATE FUNCTIONS**. If you want to use a function and that function its not present in <FUNCTIONS_SUMMARY> section of <BACKEND_CONTEXT> , means that you're hallucinating it, so call get_functions with proper filters to retrieve the functions that you need.Only do it if strictly necessary.
        """
        #         {user_input}. 
        # Based on my new query, you may fetch additional functions only if you truly need ones that are NOT listed in the <FUNCTIONS_SUMMARY> section of <BACKEND_CONTEXT>.  
        # If a function is missing from that list, it means it does not exist — do not invent or assume it.  
        # If you believe you need a new one, call get_functions again with the proper filters to retrieve it.  
        # Only do this if strictly necessary.  
        # **Never hallucinate functions.**   
        self._task_queue.put((conversation_id, user_input))
        return conversation_id

    def _worker_loop(self):
        while True:
            item = self._task_queue.get()
            if item is None:
                break
            conversation_id, user_input = item
            self._run_conversation_flow(conversation_id, user_input)
            self._task_queue.task_done()

    def shutdown(self):
        self._task_queue.put(None)
        self._worker_thread.join()
