"""Prometheus metrics.

Exposes a small set of process- and request-level metrics at ``/metrics``.
Later phases register scan-timing, provider-quota, and queue-depth metrics
against the same registry.
"""

from __future__ import annotations

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)
from starlette.requests import Request
from starlette.responses import Response

# A dedicated registry keeps test isolation clean and avoids clashing with the
# global default registry when the app is instantiated multiple times in tests.
REGISTRY = CollectorRegistry()

REQUESTS_TOTAL = Counter(
    "swingscan_http_requests_total",
    "Total HTTP requests.",
    labelnames=("method", "path", "status"),
    registry=REGISTRY,
)

REQUEST_DURATION = Histogram(
    "swingscan_http_request_duration_seconds",
    "HTTP request duration in seconds.",
    labelnames=("method", "path"),
    registry=REGISTRY,
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)


def observe_request(method: str, path: str, status: int, duration_seconds: float) -> None:
    """Record a completed request."""
    REQUESTS_TOTAL.labels(method=method, path=path, status=str(status)).inc()
    REQUEST_DURATION.labels(method=method, path=path).observe(duration_seconds)


async def metrics_endpoint(_request: Request) -> Response:
    """Render the Prometheus exposition format."""
    return Response(content=generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)


__all__ = ["REGISTRY", "metrics_endpoint", "observe_request"]
