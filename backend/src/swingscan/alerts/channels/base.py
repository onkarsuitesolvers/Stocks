"""Alert channel interface."""

from __future__ import annotations

import abc
from dataclasses import dataclass

from swingscan.domain.signals import Signal


@dataclass(frozen=True)
class AlertMessage:
    title: str
    body: str
    signal: Signal

    @classmethod
    def from_signal(cls, signal: Signal) -> AlertMessage:
        title = f"{signal.symbol} · {signal.scanner_id} · {signal.composite_score}"
        return cls(title=title, body=signal.narrative_short or title, signal=signal)


class AlertChannel(abc.ABC):
    """A delivery channel. ``id`` is the channel key used in rule configs."""

    id: str = "base"

    @abc.abstractmethod
    async def send(self, message: AlertMessage) -> None:
        """Deliver the message. Raises on unrecoverable failure."""
        raise NotImplementedError


__all__ = ["AlertChannel", "AlertMessage"]
