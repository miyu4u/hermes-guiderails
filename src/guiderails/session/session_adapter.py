from __future__ import annotations

from contextlib import AbstractContextManager
from pathlib import Path
from typing import Any


class SessionAdapter:
    def open(self, home: Path | None, *, read_only: bool) -> AbstractContextManager[Any]:
        from persistence_assembly import open_persistence, open_persistence_reader, profile_scope

        scope = profile_scope(home=home)
        if read_only:
            return open_persistence_reader(scope.profile_dir / "state.db")
        return open_persistence(scope, eager=True)

    def agent_kwargs(self, handle: Any) -> dict[str, Any]:
        return {"persistence": handle}

    def read_transcript(self, handle: Any, session_id: str) -> list[dict[str, Any]]:
        return [row.as_wire_row() for row in handle.messages.read_transcript(session_id)]

    def read_conversation(self, handle: Any, session_id: str) -> list[dict[str, Any]]:
        return [message.as_openai_message() for message in handle.messages.read_conversation(session_id)]
