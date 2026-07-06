"""Alert dispatcher — match signals to rules and deliver via channels."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from swingscan.alerts.channels.base import AlertChannel, AlertMessage
from swingscan.alerts.filters import evaluate_filter
from swingscan.alerts.throttle import Throttle
from swingscan.domain.signals import Signal
from swingscan.logging import get_logger

_logger = get_logger("swingscan.alerts.dispatcher")


@dataclass
class AlertRule:
    id: str
    filter: dict[str, Any]
    channels: list[str]
    throttle_seconds: float = 3600.0
    enabled: bool = True


@dataclass
class DeliveryRecord:
    rule_id: str
    signal_symbol: str
    channel: str
    status: str  # "sent" | "suppressed" | "failed"
    error: str = ""


@dataclass
class AlertDispatcher:
    """Routes signals to matching rules' channels, with per-key throttling."""

    channels: dict[str, AlertChannel]
    rules: list[AlertRule] = field(default_factory=list)
    throttle: Throttle | None = None

    async def dispatch(self, signals: list[Signal]) -> list[DeliveryRecord]:
        """Evaluate every signal against every enabled rule and deliver matches."""
        records: list[DeliveryRecord] = []
        for signal in signals:
            for rule in self.rules:
                if not rule.enabled or not evaluate_filter(rule.filter, signal):
                    continue
                key = f"{rule.id}:{signal.symbol}:{signal.scanner_id}"
                if self.throttle is not None and not self.throttle.allow(key):
                    records.append(DeliveryRecord(rule.id, signal.symbol, "*", "suppressed"))
                    continue
                message = AlertMessage.from_signal(signal)
                for channel_id in rule.channels:
                    records.append(await self._deliver(rule, channel_id, message))
        return records

    async def _deliver(
        self, rule: AlertRule, channel_id: str, message: AlertMessage
    ) -> DeliveryRecord:
        channel = self.channels.get(channel_id)
        if channel is None:
            return DeliveryRecord(
                rule.id, message.signal.symbol, channel_id, "failed", "channel not configured"
            )
        try:
            await channel.send(message)
        except Exception as exc:
            _logger.warning("alert.delivery_failed", channel=channel_id, error=str(exc))
            return DeliveryRecord(rule.id, message.signal.symbol, channel_id, "failed", str(exc))
        return DeliveryRecord(rule.id, message.signal.symbol, channel_id, "sent")


__all__ = ["AlertDispatcher", "AlertRule", "DeliveryRecord"]
