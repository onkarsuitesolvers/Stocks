"""Alerting: match signals against user rules and fan out to channels.

The filter DSL (:mod:`filters`) decides whether a signal matches a rule; the
dispatcher (:mod:`dispatcher`) applies throttling and sends to the rule's
channels. Channels implement a common async interface so email/telegram/webhook
are interchangeable; tests use an in-memory collector.
"""

from __future__ import annotations

from swingscan.alerts.channels.base import AlertChannel, AlertMessage
from swingscan.alerts.dispatcher import AlertDispatcher, AlertRule
from swingscan.alerts.filters import evaluate_filter
from swingscan.alerts.throttle import Throttle

__all__ = [
    "AlertChannel",
    "AlertDispatcher",
    "AlertMessage",
    "AlertRule",
    "Throttle",
    "evaluate_filter",
]
