"""In-memory collector channel — records messages for tests and previews."""

from __future__ import annotations

from swingscan.alerts.channels.base import AlertChannel, AlertMessage


class CollectorChannel(AlertChannel):
    id = "collector"

    def __init__(self) -> None:
        self.messages: list[AlertMessage] = []

    async def send(self, message: AlertMessage) -> None:
        self.messages.append(message)


__all__ = ["CollectorChannel"]
