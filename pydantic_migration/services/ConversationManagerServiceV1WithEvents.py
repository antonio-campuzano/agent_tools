
import uuid
import hashlib
import json
import logging
from typing import Dict, List, Optional
from models.ConversationState import ConversationState
from models.Response import Response
from models import AgentBase
from models.Action import Action
from colorama import Fore, Style
import threading
import queue

from pydantic_migration.models.BackendResponse import  BackendResponse
from pydantic_migration.models.SessionMemoryV2 import  SessionMemoryV2


class ConversationManagerServiceV1WithEvents:
    """
    V1 con tracking de eventos compatible con V2 (mismo OUTPUT en estructura).
    Reglas clave:
      - Estado visible: "processing" hasta que cambie a "waiting_confirmation".
      - Orden de eventos: user -> tool_call(get_functions) -> tool_call(get_attributes)
                          -> tool_call(propose_expression_to_user) -> state_update(waiting_confirmation)
                          -> proposal_update -> assistant(final).
      - No se añaden tool_result a events.
      - Mensajes internos ("This is not the user...") NO generan evento user.
      - NO se inventa contenido: sólo se normaliza estructura (p.ej., filters como lista).
    """

    def __init__(self, llm_adapter, agent: AgentBase, logger: Optional[logging.Logger] = None):
        self.memory = SessionMemoryV2()
        self.agent = agent
        self.llm = llm_adapter

        # ---- Eventos estilo V2 ----
        self._store: Dict[str, dict] = {}
        self.log = logger or logging.getLogger("uvicorn.error")
        self.log.setLevel(logging.INFO)

        # --- Infra async ---
        self._task_queue: queue.Queue = queue.Queue()
        self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker_thread.start()

    # ----------------- Helpers de eventos -----------------
    def _ensure(self, guid: str):
        if guid not in self._store:
            # Estado inicial visible: processing (no se emite evento state_update)
            self._store[guid] = {"events": [], "state": "processing", "active_proposal": None}

    def _make_event_id(self, event: dict) -> str:
        try:
            data = {k: v for k, v in event.items() if k != "event_id"}
            s = json.dumps(data, sort_keys=True, separators=(",", ":"))
            return hashlib.sha1(s.encode("utf-8")).hexdigest()[:12]
        except Exception:
            return str(uuid.uuid4())

    def add_event(self, guid: str, event: dict):
        self._ensure(guid)
        if "event_id" not in event:
            event["event_id"] = self._make_event_id(event)
        existing_ids = {e["event_id"] for e in self._store[guid]["events"]}
        if event["event_id"] in existing_ids:
            return
        self._store[guid]["events"].append(event)

    def _canonical_state(self, new_state: Optional[str]) -> Optional[str]:
        if not new_state:
            return None
        s = str(new_state).lower()
        if "waiting_confirmation" in s:
            return "waiting_confirmation"
        if "error" in s:
            return "error"
        # cualquier otro (retrieving_user_data, executing_actions, etc.) se muestra como processing
        return "processing"

    def update_state(self, guid: str, new_state: Optional[str], *, emit_event: bool = True):
        self._ensure(guid)
        canon = self._canonical_state(new_state)
        if canon is None:
            return
        prev = self._store[guid]["state"]
        self._store[guid]["state"] = canon
        # Sólo emitimos state_update para waiting_confirmation y error
        if emit_event and canon in ("waiting_confirmation", "error") and canon != prev:
            self.add_event(guid, {"type": "state_update", "state": canon})

    def update_proposal(self, guid: str, proposal: Optional[dict]):
        self._ensure(guid)
        self._store[guid]["active_proposal"] = proposal
        if proposal:
            self.add_event(guid, {"type": "proposal_update", "proposal": proposal})

    def get_conversation(self, guid: str) -> List[dict]:
        self._ensure(guid)
        return self._store[guid]["events"]

    def get_conversation_object(self, guid: str) -> dict:
        self._ensure(guid)
        return {
            "conversation_id": guid,
            "state": self._store[guid]["state"],
            "active_proposal": self._store[guid]["active_proposal"],
            "events": self._store[guid]["events"],
        }

    # ----------------- Normalización estructural -----------------
    def _is_internal_backend_message(self, text: str) -> bool:
        return text.strip().startswith("This is not the user.")

    def _normalize_tool_call_args(self, action: Action) -> dict:
        """
        Mapea Action.parameters -> args dict sin inventar contenido.
        - Convierte filters "a,b,c" -> ["a","b","c"]
        - Asegura tipos básicos (string para bre_expression si llega no-string)
        - Deja pasar reasoning, user_query, etc. sólo si vienen en los parámetros del action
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
                        # Si llega en otro tipo, intenta encapsular
                        args[field] = [str(val)]
                elif field == "bre_expression":
                    args[field] = val if isinstance(val, str) else str(val)
                else:
                    args[field] = val
        return args

    # ----------------- Métodos V1 con eventos -----------------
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
        """Turno LLM. Añade user event salvo que sea interno. No añade assistant aquí."""
        self._ensure(conversation_id)

        # Estado visible se mantiene "processing" aquí
        if not self._is_internal_backend_message(user_input):
            self.memory.add("user", conversation_id, user_input)
            self.add_event(conversation_id, {"type": "user", "text": user_input})
        else:
            # Añadimos a la memoria para contexto del LLM, pero NO al events
            self.memory.add("user", conversation_id, user_input)

        messages = self.memory.get_session_messages(conversation_id)
        response = self.llm.complete(messages, response_model=Response)

        # Identificador del turno
        r_guid = str(uuid.uuid4())
        response.id = r_guid
        self.memory.set_session_response(conversation_id, response)
        self.memory.add("model", conversation_id, response.text)

        # Registrar tool_calls (no assistant todavía)
        if response.actions:
            for action in response.actions:
                args = self._normalize_tool_call_args(action)
                self.add_event(conversation_id, {
                    "type": "tool_call",
                    "tool": action.name,
                    "args": args
                })

        # Normaliza estado visible pero sin emitir evento aún
        self.update_state(conversation_id, response.conversation_state, emit_event=False)
        self.print_actions(response.actions, conversation_id)
        return response

    def action_is_allowed(self):
        return True

    def execute_action(self, conversation_id: str, action: Action) -> BackendResponse:
        # Ejecuta la tool, pero NO registrar tool_result en events (para igualar V2)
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

        # Mantener estado visible en "processing" aquí (no emitir eventos)
        if conversation_state == ConversationState.RETRIEVING_USER_DATA:
            user_data_result = self.retrieve_user_data(conversation_id)
            if len(user_data_result) > 0:
                # Realimentación al LLM, pero SIN evento user
                self.send_message(
                    f"This is not the user. This is a backend response for you to have more context : \n {user_data_result}",
                    conversation_id
                )

        elif conversation_state == ConversationState.EXECUTING_ACTIONS:
            user_requested_action_results = self.execute_user_requested_actions(conversation_id)
            if len(user_requested_action_results) > 0:
                # Realimentación al LLM, pero SIN evento user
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
        Emite: state_update(waiting_confirmation) -> proposal_update -> assistant
        tomando la propuesta de la acción propose_expression_to_user si está disponible.
        No inventa contenido; si faltan campos, sólo se usan los presentes.
        """
        response = self.memory.get_session_last_response(conversation_id)
        if not response or not response.actions:
            return

        # Localiza la última propose_expression_to_user del turno
        propose = None
        for action in response.actions:
            if action.name == "propose_expression_to_user":
                propose = action

        if not propose:
            return

        args = self._normalize_tool_call_args(propose)
        plain_english = args.get("plain_english")
        bre_expression = args.get("bre_expression")

        # 1) state_update(waiting_confirmation)
        self.update_state(conversation_id, "waiting_confirmation", emit_event=True)

        # 2) proposal_update con estructura plana (solo con lo que exista)
        proposal: dict = {"requires_confirmation": True}
        if plain_english is not None:
            proposal["plain_english"] = plain_english
        if bre_expression is not None:
            proposal["bre_expression"] = bre_expression
        self.update_proposal(conversation_id, proposal)

        # 3) assistant final. Si hay plain_english, lo usamos; si no, omitimos texto extra.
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

        # Actualiza estado visible
        self._store[conversation_id]["state"] = "waiting_confirmation"

        # Devuelve BackendResponse-like mínima por compatibilidad si lo necesitas
        br = BackendResponse(
            success=True,
            data=bre_expression if isinstance(bre_expression, str) else (bre_expression if bre_expression is not None else ""),
            message=plain_english if isinstance(plain_english, str) else (plain_english if plain_english is not None else ""),
            entity="active_proposal"
        )
        br.conversation_id = conversation_id
        return br

    # ----------------- Infra async -----------------
    def _run_conversation_flow(self, conversation_id: str, user_input: str):
        try:
            # 1) Primer turno LLM
            self.send_message(user_input, conversation_id)

            # 2) Ejecuta actions y realimenta al LLM mientras el modelo esté “recuperando”
            while self.memory.get_session_last_response(conversation_id).conversation_state == ConversationState.RETRIEVING_USER_DATA:
                self.apply_actions(conversation_id)

            # 3) Si quedó en WAITING_CONFIRMATION, generar proposal + assistant final
            if self.memory.get_session_last_response(conversation_id).conversation_state == ConversationState.WAITING_CONFIRMATION:
                self.handle_waiting_confirmation(conversation_id)

        except Exception as ex:
            self.add_event(conversation_id, {"type": "error", "error": str(ex)})
            self.update_state(conversation_id, "error")

    def start_conversation_async(self, user_input: str) -> str:
        """
        NON-blocking: crea id y encola procesamiento.
        Estado visible inicial: processing. No añadimos evento state_update.
        """
        conversation_id = str(uuid.uuid4())
        self._ensure(conversation_id)
        self.memory.start_session(conversation_id, self.agent.system_prompt)
        self._task_queue.put((conversation_id, user_input))
        return conversation_id

    def send_message_async(self, user_input: str, conversation_id: str) -> str:
        """Encola un mensaje para procesarlo en background (sin duplicar evento user interno)."""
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
