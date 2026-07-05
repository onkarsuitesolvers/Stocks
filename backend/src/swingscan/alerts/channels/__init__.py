"""Alert delivery channels."""

from __future__ import annotations

from swingscan.alerts.channels.base import AlertChannel, AlertMessage
from swingscan.alerts.channels.collector import CollectorChannel
from swingscan.alerts.channels.console import ConsoleChannel
from swingscan.alerts.channels.webhook import WebhookChannel

__all__ = [
    "AlertChannel",
    "AlertMessage",
    "CollectorChannel",
    "ConsoleChannel",
    "WebhookChannel",
]
