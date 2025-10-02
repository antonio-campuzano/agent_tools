import hashlib
import json
import uuid
import asyncio
import time
import logging
from typing import Dict, List, Optional, Callable, Any
from collections.abc import AsyncIterable

from pydantic_ai import (
    AgentStreamEvent,
    FunctionToolCallEvent,
    FinalResultEvent,
)


class ConversationManagerServiceV2:
    def __init__(self, logger: Optional[logging.Logger] = None):
        """Conversation manager with in-memory store and structured logging.

        logger: optional custom logger; if None, uses module logger.
        """
        # {guid: {"events": [...], "state": Optional[str], "active_proposal": Optional[dict]}}
        self._store: Dict[str, dict] = {}
        # usar uvicorn.error asegura visibilidad bajo FastAPI
        self.log = logger or logging.getLogger("uvicorn.error")
        self.log.setLevel(logging.INFO)

    def _ensure(self, guid: str):
        if guid not in self._store:
            self._store[guid] = {"events": [], "state": None, "active_proposal": None}

    def start_conversation(self) -> str:
        guid = str(uuid.uuid4())
        self._store[guid] = {"events": [], "state": "processing", "active_proposal": None}
        self.log.info(f"[conversation.start] guid={guid}")
        return guid
    def _make_event_id(self, event: dict) -> str:
        """Deterministic short hash for event content."""
        try:
            # quitamos el event_id si viene para evitar recursividad
            data = {k: v for k, v in event.items() if k != "event_id"}
            s = json.dumps(data, sort_keys=True, separators=(",", ":"))
            return hashlib.sha1(s.encode("utf-8")).hexdigest()[:12]  # 12 chars = enough
        except Exception:
            # fallback a uuid si falla
            return str(uuid.uuid4())
        
    def add_event(self, guid: str, event: dict):
        self._ensure(guid)
        if "event_id" not in event:
            event["event_id"] = self._make_event_id(event)
        # evitar duplicados exactos
        existing_ids = {e["event_id"] for e in self._store[guid]["events"]}
        if event["event_id"] in existing_ids:
            self.log.debug("[event.duplicate] guid=%s id=%s type=%s", guid, event["event_id"], event.get("type"))
            return
        self._store[guid]["events"].append(event)
        self.log.debug(
            "[event.added] guid=%s type=%s id=%s total_events=%s",
            guid, event.get("type"), event["event_id"], len(self._store[guid]["events"])
        )


    def update_state(self, guid: str, new_state: Optional[str]):
        self._ensure(guid)
        self._store[guid]["state"] = new_state
        self.add_event(guid, {"type": "state_update", "state": new_state})
        self.log.info("[state.update] guid=%s state=%s", guid, new_state)

    def update_proposal(self, guid: str, proposal: Optional[dict]):
        """Guardar la última propuesta activa."""
        self._ensure(guid)
        self._store[guid]["active_proposal"] = proposal
        if proposal:
            self.add_event(guid, {"type": "proposal_update", "proposal": proposal})
            self.log.info(
                "[proposal.update] guid=%s bre_expression=%s", guid, proposal.get("bre_expression") if isinstance(proposal, dict) else None
            )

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

    def end_conversation(self, guid: str):
        self._store.pop(guid, None)

    # ------------------ Primer mensaje (bloqueante) ------------------
    async def handle_first_message(self, agent, user_input: str):
        guid = self.start_conversation()
        self.add_event(guid, {"type": "user", "text": user_input})
        self.log.info("[turn.first.start] guid=%s", guid)
        start = time.perf_counter()

        async def trace(ctx, events: AsyncIterable[AgentStreamEvent]):
            async for e in events:
                if isinstance(e, FunctionToolCallEvent):
                    self.add_event(
                        guid,
                        {"type": "tool_call", "tool": e.part.tool_name, "args": e.part.args},
                    )
                    self.log.debug(
                        "[tool.call] guid=%s tool=%s args_keys=%s", guid, e.part.tool_name, list(getattr(e.part.args, 'keys', lambda: [])()) if hasattr(e.part.args, 'keys') else None
                    )
        try:
            async with agent.run_stream(user_input, event_stream_handler=trace) as run:
                result_obj = await run.get_output()
                state = getattr(result_obj, "conversation_state", None)
                self.update_state(guid, state)

                proposal = getattr(result_obj, "tool_return", None)
                if proposal:
                    try:
                        self.update_proposal(guid, proposal.model_dump())  # type: ignore[attr-defined]
                    except Exception:
                        self.update_proposal(guid, proposal)

                self.add_event(
                    guid,
                    {
                        "type": "assistant",
                        "text": getattr(result_obj, "text", None),
                        "state": state,
                    },
                )
                duration = (time.perf_counter() - start) * 1000
                self.log.info(
                    "[turn.first.end] guid=%s state=%s duration_ms=%.1f text_chars=%s", guid, state, duration, len(getattr(result_obj, 'text', '') or '')
                )
                return guid, result_obj
        except Exception as ex:
            duration = (time.perf_counter() - start) * 1000
            self.log.error("[turn.first.error] guid=%s duration_ms=%.1f error=%s", guid, duration, ex, exc_info=True)
            self.add_event(guid, {"type": "error", "error": str(ex)})
            self.update_state(guid, "error")
            raise

    # ------------------ Primer mensaje (background async) ------------------
    def start_conversation_async(self, agent, user_input: str) -> str:
        guid = self.start_conversation()
        self.add_event(guid, {"type": "user", "text": user_input})
        self.log.info("[turn.first.async.start] guid=%s", guid)

        async def _first_turn():
            start = time.perf_counter()
            async def trace(ctx, events: AsyncIterable[AgentStreamEvent]):
                async for e in events:
                    if isinstance(e, FunctionToolCallEvent):
                        self.add_event(
                            guid,
                            {"type": "tool_call", "tool": e.part.tool_name, "args": e.part.args},
                        )
                        self.log.debug(
                            "[tool.call] guid=%s tool=%s args_keys=%s", guid, e.part.tool_name, list(getattr(e.part.args, 'keys', lambda: [])()) if hasattr(e.part.args, 'keys') else None
                        )

            try:
                async with agent.run_stream(
                    user_input, event_stream_handler=trace
                ) as run:
                    result_obj = await run.get_output()
                    state = getattr(result_obj, "conversation_state", None)
                    self.update_state(guid, state)

                    proposal = getattr(result_obj, "tool_return", None)
                    if proposal:
                        try:
                            self.update_proposal(guid, proposal.model_dump())
                        except Exception:
                            self.update_proposal(guid, proposal)

                    self.add_event(
                        guid,
                        {
                            "type": "assistant",
                            "text": getattr(result_obj, "text", None),
                            "state": state,
                        },
                    )
                    duration = (time.perf_counter() - start) * 1000
                    self.log.info(
                        "[turn.first.async.end] guid=%s state=%s duration_ms=%.1f", guid, state, duration
                    )
            except Exception as ex:
                duration = (time.perf_counter() - start) * 1000
                self.add_event(guid, {"type": "error", "error": str(ex)})
                self.update_state(guid, "error")
                self.log.error(
                    "[turn.first.async.error] guid=%s duration_ms=%.1f error=%s", guid, duration, ex, exc_info=True
                )

        asyncio.create_task(_first_turn())
        return guid

    # ------------------ Followup ------------------
    async def handle_followup(self, agent, guid: str, user_input: str):
        if guid not in self._store:
            raise ValueError("No existe conversación con ese ID")
        start = time.perf_counter()
        self.log.info("[turn.followup.start] guid=%s", guid)
        # Registrar mensaje del usuario
        self.add_event(guid, {"type": "user", "text": user_input})
        self.update_state(guid, "processing")

        # Construir contexto con la propuesta activa
        active_proposal = self._store[guid]["active_proposal"]
        if active_proposal:
            context = (
                f"The current active proposal is:\n"
                f"{active_proposal['bre_expression']}\n"
                f"({active_proposal['plain_english']})\n\n"
                f"User says: {user_input}"
            )
        else:
            context = user_input

        async def trace(ctx, events: AsyncIterable[AgentStreamEvent]):
            async for e in events:
                if isinstance(e, FunctionToolCallEvent):
                    self.add_event(
                        guid,
                        {
                            "type": "tool_call",
                            "tool": e.part.tool_name,
                            "args": e.part.args,
                        },
                    )

        # Ejecutar el turno del LLM
        try:
            async with agent.run_stream(context, event_stream_handler=trace) as run:
                result_obj = await run.get_output()

                # Actualizar estado
                state = getattr(result_obj, "conversation_state", None)
                self.update_state(guid, state)

                # Actualizar propuesta si la hubo
                proposal = getattr(result_obj, "tool_return", None)
                if proposal:
                    try:
                        self.update_proposal(guid, proposal.model_dump())  # type: ignore[attr-defined]
                    except Exception:
                        self.update_proposal(guid, proposal)

                # Guardar respuesta final del asistente
                self.add_event(
                    guid,
                    {
                        "type": "assistant",
                        "text": getattr(result_obj, "text", None),
                        "state": state,
                    },
                )
                duration = (time.perf_counter() - start) * 1000
                self.log.info(
                    "[turn.followup.end] guid=%s state=%s duration_ms=%.1f text_chars=%s", guid, state, duration, len(getattr(result_obj, 'text', '') or '')
                )
                return result_obj
        except Exception as ex:
            duration = (time.perf_counter() - start) * 1000
            self.add_event(guid, {"type": "error", "error": str(ex)})
            self.update_state(guid, "error")
            self.log.error(
                "[turn.followup.error] guid=%s duration_ms=%.1f error=%s", guid, duration, ex, exc_info=True
            )
            raise

