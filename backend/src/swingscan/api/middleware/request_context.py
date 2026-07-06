"""Request-context middleware.

Assigns every request a stable ``request_id`` (echoing an inbound
``X-Request-ID`` when present, otherwise minting a UUID), binds it into the
structlog contextvars so every log line emitted while handling the request
carries it, and returns it on the response. Also emits a structured access log
with method, path, status, and duration, and records request metrics.
"""

from __future__ import annotations

import time
import uuid

from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from swingscan.api.metrics import observe_request
from swingscan.logging import bind_contextvars, clear_contextvars, get_logger

_HEADER = "X-Request-ID"
_logger = get_logger("swingscan.access")


class RequestContextMiddleware:
    """Pure-ASGI middleware binding request context and timing."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)
        request_id = request.headers.get(_HEADER) or uuid.uuid4().hex
        start = time.perf_counter()
        status_holder = {"status": 500}

        clear_contextvars()
        bind_contextvars(
            request_id=request_id,
            method=request.method,
            path=request.url.path,
        )

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                status_holder["status"] = message["status"]
                headers = message.setdefault("headers", [])
                headers.append((_HEADER.encode(), request_id.encode()))
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            duration = time.perf_counter() - start
            status = status_holder["status"]
            # Use the matched route template (not the raw path) as the metric
            # label to keep Prometheus label cardinality bounded.
            route = scope.get("route")
            metric_path = getattr(route, "path", None) or request.url.path
            observe_request(request.method, metric_path, status, duration)

            # Do not log the readiness/liveness probes at info to avoid noise.
            is_probe = request.url.path.endswith(("/healthz", "/readyz"))
            log = _logger.debug if is_probe else _logger.info
            log(
                "request.completed",
                status=status,
                duration_ms=round(duration * 1000, 2),
            )
            clear_contextvars()


__all__ = ["RequestContextMiddleware"]
