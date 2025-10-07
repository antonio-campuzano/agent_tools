import json
import uuid
import hashlib
import logging
from typing import Dict, List, Optional


class BaseConversationManagerService:
    """Shared event store & proposal helpers for conversation manager services.

    Provides:
      - In-memory store handling (events/state/active_proposal)
      - Deterministic event id hashing & duplicate suppression
      - Event / proposal addition helpers
      - Retrieval helpers

    Subclasses are responsible for:
      - update_state semantics (when to emit events, canonicalization, etc.)
      - Conversation lifecycle & concurrency model
    """

    def __init__(self, logger: Optional[logging.Logger] = None, *, default_initial_state: Optional[str] = None):
        self._default_initial_state = default_initial_state
        # Internal store shape: {guid: {"events": [...], "state": Optional[str], "active_proposal": Optional[dict]}}
        self._store: Dict[str, dict] = {}
        self.log = logger or logging.getLogger("uvicorn.error")
        # Avoid overwriting user supplied level
        if not self.log.handlers:
            self.log.setLevel(logging.INFO)

    # ----------------- Core store helpers -----------------
    def _ensure(self, guid: str):
        if guid not in self._store:
            self._store[guid] = {
                "events": [],
                "state": self._default_initial_state,
                "active_proposal": None,
            }

    # ----------------- Event helpers -----------------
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
            self.log.debug(
                "[event.duplicate] guid=%s id=%s type=%s", guid, event["event_id"], event.get("type")
            )
            return
        self._store[guid]["events"].append(event)
        self.log.debug(
            "[event.added] guid=%s type=%s id=%s total=%s",
            guid,
            event.get("type"),
            event["event_id"],
            len(self._store[guid]["events"]),
        )

    # ----------------- Proposal helpers -----------------
    def update_proposal(self, guid: str, proposal: Optional[dict]):
        self._ensure(guid)
        self._store[guid]["active_proposal"] = proposal
        if proposal:
            self.add_event(guid, {"type": "proposal_update", "proposal": proposal})
            self.log.info(
                "[proposal.update] guid=%s bre_expression=%s", guid, proposal.get("bre_expression") if isinstance(proposal, dict) else None
            )

    # ----------------- Retrieval -----------------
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

    # ----------------- Hooks for subclasses -----------------
    def update_state(self, guid: str, new_state: Optional[str]):  # pragma: no cover - to be overridden
        """Subclasses must implement their own state update semantics."""
        raise NotImplementedError
