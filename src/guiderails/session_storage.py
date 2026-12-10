"""Compatibility boundary for Hermes session storage."""
from __future__ import annotations

from contextlib import AbstractContextManager, ExitStack, closing
import logging
from pathlib import Path
from typing import Any, Protocol


logger = logging.getLogger(__name__)


class SessionInterface(Protocol):
    def open(self, home: Path | None, *, read_only: bool) -> AbstractContextManager[Any]: ...
    def agent_kwargs(self, handle: Any) -> dict[str, Any]: ...
    def read_transcript(self, handle: Any, session_id: str) -> list[dict[str, Any]]: ...
    def read_conversation(self, handle: Any, session_id: str) -> list[dict[str, Any]]: ...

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

class SessionStorage:
    """Open each adapter lazily and own its handle until close."""

    def __init__(
        self,
        legacy: SessionInterface,
        primary: SessionInterface | None,
        *,
        home: Path | None = None,
        read_only: bool = False,
    ) -> None:
        self._adapters = (primary, legacy)
        self._home = home
        self._read_only = read_only
        self._handles: dict[int, Any] = {}
        self._cleanup = ExitStack()
        self._closed = False

    def _call(self, method: str, *args: Any, **kwargs: Any) -> Any:
        if self._closed:
            raise RuntimeError("Session storage is closed")
        primary_error: Exception | None = None
        for index, adapter in enumerate(self._adapters):
            if adapter is None:
                continue
            try:
                if index not in self._handles:
                    self._handles[index] = self._cleanup.enter_context(
                        adapter.open(self._home, read_only=self._read_only)
                    )
                return getattr(adapter, method)(self._handles[index], *args, **kwargs)
            except Exception as exc:
                if index == 1:
                    if primary_error is not None:
                        raise exc from primary_error
                    raise
                primary_error = exc
                logger.debug("Primary session %s failed (%s); trying legacy", method, type(exc).__name__)
        raise RuntimeError("No session adapter configured")

    def agent_kwargs(self) -> dict[str, Any]:
        """Return the native keyword and handle for the installed AIAgent."""
        return self._call("agent_kwargs")

    def read_transcript(self, session_id: str) -> list[dict[str, Any]]:
        return self._call("read_transcript", session_id)

    def read_conversation(self, session_id: str) -> list[dict[str, Any]]:
        return self._call("read_conversation", session_id)
    def close(self) -> None:
        self._closed = True
        self._cleanup.close()

    def __enter__(self) -> SessionStorage:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()