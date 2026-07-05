"""In-memory throttle to deduplicate alerts.

Keyed by an arbitrary string (typically ``rule:symbol:scanner``), the throttle
suppresses repeats within a rolling window. The clock is injectable so behavior
is deterministic in tests (no wall-clock dependency).
"""

from __future__ import annotations

from collections.abc import Callable


class Throttle:
    def __init__(self, window_seconds: float, *, clock: Callable[[], float]) -> None:
        self._window = window_seconds
        self._clock = clock
        self._last: dict[str, float] = {}

    def allow(self, key: str) -> bool:
        """Return True if an alert for ``key`` is allowed now, recording the time."""
        now = self._clock()
        last = self._last.get(key)
        if last is not None and now - last < self._window:
            return False
        self._last[key] = now
        return True

    def reset(self) -> None:
        self._last.clear()


__all__ = ["Throttle"]
