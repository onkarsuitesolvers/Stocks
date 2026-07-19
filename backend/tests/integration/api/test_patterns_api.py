"""Integration tests for the pattern catalog, universe scan, and
pattern-backtest endpoints."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration


async def test_list_patterns(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/patterns")
    assert resp.status_code == 200
    body = resp.json()
    ids = {p["id"] for p in body}
    assert "double_bottom" in ids
    assert "hammer" in ids
    symmetrical = next(p for p in body if p["id"] == "symmetrical_triangle")
    assert symmetrical["backtestable"] is False
    double_bottom = next(p for p in body if p["id"] == "double_bottom")
    assert double_bottom["backtestable"] is True


async def test_scan_structural_pattern(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/patterns/scan",
        json={
            "pattern_id": "double_bottom",
            "provider": "synthetic",
            "lookback": 300,
            "min_probability": 0,
            "limit": 10,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["pattern_id"] == "double_bottom"
    assert isinstance(body["matches"], list)
    for match in body["matches"]:
        assert match["pattern_id"] == "double_bottom"
        assert match["status"] == "forming"
        assert 0 <= match["probability"] <= 99
    scores = [m["probability"] for m in body["matches"]]
    assert scores == sorted(scores, reverse=True)


async def test_scan_unknown_pattern(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/patterns/scan",
        json={"pattern_id": "not_a_pattern", "provider": "synthetic"},
    )
    assert resp.status_code == 422


async def test_backtest_structural_pattern(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/patterns/backtest",
        json={
            "ticker": "RELIANCE.NS",
            "pattern_id": "double_bottom",
            "provider": "synthetic",
            "lookback": 800,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["symbol"] == "RELIANCE.NS"
    assert body["pattern_id"] == "double_bottom"
    assert "win_rate" in body["metrics"]
    for trade in body["trades"]:
        assert trade["exit_reason"] in {"stopped", "target", "expired"}


async def test_backtest_symmetrical_triangle_rejected(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/patterns/backtest",
        json={
            "ticker": "RELIANCE.NS",
            "pattern_id": "symmetrical_triangle",
            "provider": "synthetic",
        },
    )
    assert resp.status_code == 422


async def test_backtest_candlestick_pattern_rejected(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/patterns/backtest",
        json={"ticker": "RELIANCE.NS", "pattern_id": "hammer", "provider": "synthetic"},
    )
    assert resp.status_code == 422
