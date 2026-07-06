"""Integration tests for the system routes and app wiring."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration


async def test_healthz(client: AsyncClient) -> None:
    resp = await client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
    # The request-context middleware echoes a request id.
    assert resp.headers.get("X-Request-ID")


async def test_healthz_echoes_inbound_request_id(client: AsyncClient) -> None:
    resp = await client.get("/healthz", headers={"X-Request-ID": "abc-123"})
    assert resp.headers.get("X-Request-ID") == "abc-123"


async def test_readyz_ok_with_no_checks(client: AsyncClient) -> None:
    resp = await client.get("/readyz")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["checks"] == {}


async def test_readyz_degraded_when_check_fails(client: AsyncClient) -> None:
    from swingscan.api.routes.system import (
        clear_readiness_checks,
        register_readiness_check,
    )

    async def failing() -> tuple[bool, str]:
        return False, "db down"

    register_readiness_check("db", failing)
    try:
        resp = await client.get("/readyz")
        assert resp.status_code == 503
        body = resp.json()
        assert body["status"] == "degraded"
        assert body["checks"]["db"] == "db down"
    finally:
        clear_readiness_checks()


async def test_readyz_survives_check_exception(client: AsyncClient) -> None:
    from swingscan.api.routes.system import (
        clear_readiness_checks,
        register_readiness_check,
    )

    async def boom() -> tuple[bool, str]:
        raise RuntimeError("kaboom")

    register_readiness_check("redis", boom)
    try:
        resp = await client.get("/readyz")
        assert resp.status_code == 503
        assert "kaboom" in resp.json()["checks"]["redis"]
    finally:
        clear_readiness_checks()


async def test_version(client: AsyncClient) -> None:
    resp = await client.get("/version")
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "SwingScan"
    assert body["environment"] == "test"
    assert body["git_sha"] == "test-sha"


async def test_metrics_endpoint(client: AsyncClient) -> None:
    # Make a request first so a metric is recorded.
    await client.get("/healthz")
    resp = await client.get("/metrics")
    assert resp.status_code == 200
    assert "swingscan_http_requests_total" in resp.text


async def test_v1_meta(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/meta")
    assert resp.status_code == 200
    body = resp.json()
    assert body["version"] == "v1"
    assert "scan" in body["resource_groups"]


async def test_openapi_available(client: AsyncClient) -> None:
    resp = await client.get("/openapi.json")
    assert resp.status_code == 200
    schema = resp.json()
    assert schema["info"]["title"] == "SwingScan"
    assert "/healthz" in schema["paths"]


async def test_unknown_route_error_envelope(client: AsyncClient) -> None:
    resp = await client.get("/does-not-exist")
    assert resp.status_code == 404
    body = resp.json()
    assert "error" in body
    assert body["error"]["code"]
    assert "message" in body["error"]
