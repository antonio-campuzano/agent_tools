import uuid
import asyncio
import time
import logging
from typing import Optional
from collections.abc import AsyncIterable

from pydantic_ai import AgentStreamEvent, FunctionToolCallEvent

from .BaseConversationManagerService import BaseConversationManagerService


class ConversationManagerServiceV2(BaseConversationManagerService):
    def __init__(self, logger: Optional[logging.Logger] = None):
        super().__init__(logger=logger, default_initial_state=None)

    def start_conversation(self) -> str:
        guid = str(uuid.uuid4())
        self._store[guid] = {"events": [], "state": "processing", "active_proposal": None}
        self.log.info(f"[conversation.start] guid={guid}")
        return guid
    def update_state(self, guid: str, new_state: Optional[str]):
        self._ensure(guid)
        self._store[guid]["state"] = new_state
        self.add_event(guid, {"type": "state_update", "state": new_state})
        self.log.info("[state.update] guid=%s state=%s", guid, new_state)

    def end_conversation(self, guid: str):
        self._store.pop(guid, None)

    # ------------------ First message (blocking) ------------------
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

    # ------------------ First message (background async) ------------------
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

    # ------------------ Follow-up turns ------------------
    async def handle_followup(self, agent, guid: str, user_input: str):
        if guid not in self._store:
            raise ValueError("Conversation ID not found")
        start = time.perf_counter()
        self.log.info("[turn.followup.start] guid=%s", guid)
        # Register user message
        self.add_event(guid, {"type": "user", "text": user_input})
        self.update_state(guid, "processing")

        # Build context with the active proposal if present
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

        # Run the LLM turn
        try:
            async with agent.run_stream(context, event_stream_handler=trace) as run:
                result_obj = await run.get_output()

                # Update state
                state = getattr(result_obj, "conversation_state", None)
                self.update_state(guid, state)

                # Update proposal if present
                proposal = getattr(result_obj, "tool_return", None)
                if proposal:
                    try:
                        self.update_proposal(guid, proposal.model_dump())  # type: ignore[attr-defined]
                    except Exception:
                        self.update_proposal(guid, proposal)

                # Store assistant final response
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

