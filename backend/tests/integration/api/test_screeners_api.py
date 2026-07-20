"""Integration tests for the EMA trend-retest screener endpoint."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration


async def test_ema_trend_scan_default_period(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/screeners/ema-trend",
        json={"provider": "synthetic", "min_probability": 0, "limit": 10},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["ema_period"] == 21
    assert isinstance(body["matches"], list)
    for match in body["matches"]:
        assert match["ema_period"] == 21
        assert 0 <= match["probability"] <= 99
        assert match["candle_pattern"] in {
            "hammer",
            "bullish_engulfing",
            "piercing_line",
            "bullish_marubozu",
        }
    scores = [m["probability"] for m in body["matches"]]
    assert scores == sorted(scores, reverse=True)


async def test_ema_trend_scan_custom_period(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/screeners/ema-trend",
        json={
            "provider": "synthetic",
            "ema_period": 9,
            "min_probability": 0,
            "limit": 5,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["ema_period"] == 9
    for match in body["matches"]:
        assert match["ema_period"] == 9


async def test_ema_trend_scan_invalid_period_rejected(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/screeners/ema-trend",
        json={"provider": "synthetic", "ema_period": 1},
    )
    assert resp.status_code == 422


async def test_ema_trend_scan_invalid_timeframe_rejected(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/screeners/ema-trend",
        json={"provider": "synthetic", "timeframe": "not-a-timeframe"},
    )
    assert resp.status_code == 422
