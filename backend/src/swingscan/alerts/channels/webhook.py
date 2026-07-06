"""Webhook channel — POSTs the alert as JSON to a configured URL."""

from __future__ import annotations

import httpx

from swingscan.alerts.channels.base import AlertChannel, AlertMessage
from swingscan.errors import AlertChannelNotConfiguredError


class WebhookChannel(AlertChannel):
    id = "webhook"

    def __init__(
        self, url: str | None, *, timeout: float = 5.0, client: httpx.AsyncClient | None = None
    ) -> None:
        self._url = url
        self._timeout = timeout
        self._client = client

    async def send(self, message: AlertMessage) -> None:
        if not self._url:
            raise AlertChannelNotConfiguredError("webhook url is not configured")
        payload = {
            "title": message.title,
            "body": message.body,
            "symbol": message.signal.symbol,
            "scanner_id": message.signal.scanner_id,
            "bias": message.signal.bias.value,
            "composite_score": message.signal.composite_score,
            "entry": message.signal.levels.entry.price,
            "stop": message.signal.levels.stop.price,
        }
        if self._client is not None:
            resp = await self._client.post(self._url, json=payload)
            resp.raise_for_status()
            return
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.post(self._url, json=payload)
            resp.raise_for_status()


__all__ = ["WebhookChannel"]
