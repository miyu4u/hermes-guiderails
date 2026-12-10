from __future__ import annotations

from contextlib import AbstractContextManager, closing
from pathlib import Path
from typing import Any


class LegacySessionAdapter:
    def open(self, home: Path | None, *, read_only: bool) -> AbstractContextManager[Any]:
        from hermes_state import SessionDB

        return closing(SessionDB(None if home is None else home / "state.db", read_only=read_only))

    def agent_kwargs(self, handle: Any) -> dict[str, Any]:
        return {"session_db": handle}

    def read_transcript(self, handle: Any, session_id: str) -> list[dict[str, Any]]:
        return handle.get_messages(session_id)

    def read_conversation(self, handle: Any, session_id: str) -> list[dict[str, Any]]:
        return handle.get_messages_as_conversation(session_id)
