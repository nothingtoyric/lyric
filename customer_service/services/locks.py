from __future__ import annotations

import asyncio


class SessionLockRegistry:
    """In-process per-session lock for single-worker Phase 1."""

    def __init__(self) -> None:
        self._locks: dict[int, asyncio.Lock] = {}

    def lock_for(self, session_id: int) -> asyncio.Lock:
        lock = self._locks.get(session_id)
        if lock is None:
            lock = asyncio.Lock()
            self._locks[session_id] = lock
        return lock


SESSION_LOCKS = SessionLockRegistry()
