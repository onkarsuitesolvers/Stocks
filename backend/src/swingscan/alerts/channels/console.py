"""Console channel — logs alerts via structlog."""

from __future__ import annotations

from swingscan.alerts.channels.base import AlertChannel, AlertMessage
from swingscan.logging import get_logger

_logger = get_logger("swingscan.alerts")


class ConsoleChannel(AlertChannel):
    id = "console"

    async def send(self, message: AlertMessage) -> None:
        _logger.info(
            "alert",
            title=message.title,
            symbol=message.signal.symbol,
            scanner_id=message.signal.scanner_id,
            score=message.signal.composite_score,
        )


__all__ = ["ConsoleChannel"]
