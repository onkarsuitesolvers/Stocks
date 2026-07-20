"""Integration tests for the scan and symbol API endpoints."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration


async def test_list_scanners(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/scan/scanners")
    assert resp.status_code == 200
    scanners = resp.json()
    assert len(scanners) >= 18
    ids = {s["id"] for s in scanners}
    assert "double_bottom" in ids
    assert all({"id", "category", "version", "lookback_bars"} <= set(s) for s in scanners)


async def test_run_scan_post(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/scan/run",
        json={"ticker": "RELIANCE", "provider": "synthetic", "lookback": 400},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["symbol"] == "RELIANCE"
    assert body["timeframe"] == "1d"
    assert body["errors"] == {}
    for sig in body["signals"]:
        assert 0 <= sig["composite_score"] <= 100
        assert sig["levels"]["entry"]["price"] > 0
        assert sig["narrative_short"]
        assert sig["scores"] is not None


async def test_run_scan_get(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/scan/run/TCS?provider=synthetic&min_score=0")
    assert resp.status_code == 200
    assert resp.json()["symbol"] == "TCS"


async def test_run_scan_min_score_filter(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/scan/run/INFY?provider=synthetic&min_score=101")
    # min_score is capped at 100 by validation; 101 → 422.
    assert resp.status_code == 422


async def test_invalid_timeframe(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/scan/run/TCS?provider=synthetic&timeframe=13m")
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "validation_failed"


async def test_unknown_provider(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/scan/run/TCS?provider=nonexistent")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "not_found"


async def test_symbol_chart(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/symbols/RELIANCE/chart?provider=synthetic&lookback=300")
    assert resp.status_code == 200
    body = resp.json()
    assert body["symbol"] == "RELIANCE"
    assert len(body["candles"]) == 300
    first = body["candles"][0]
    assert {"ts", "o", "h", "l", "c", "v"} <= set(first)
    assert "ema_20" in body["overlays"]
    assert "rsi" in body["overlays"]
    assert isinstance(body["levels"], list)
    assert "rsi" in body["indicators"]


async def test_symbol_indicators(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/symbols/TCS/indicators?provider=synthetic")
    assert resp.status_code == 200
    snap = resp.json()
    assert "adx" in snap
    assert "ema_20" in snap


async def test_symbol_analysis(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/symbols/RELIANCE/analysis?provider=synthetic&lookback=300")
    assert resp.status_code == 200
    body = resp.json()
    assert body["symbol"] == "RELIANCE"
    assert body["timeframe"] == "1d"
    assert body["provider"] == "synthetic"
    assert len(body["candles"]) == 300
    assert body["trend"]["direction"] in {"uptrend", "downtrend", "sideways"}
    for line in body["trendlines"]:
        assert line["kind"] in {"support", "resistance"}
        assert {"label", "ts", "index", "price"} <= set(line["start"])
    for level in body["support_resistance"]:
        assert level["kind"] in {"support", "resistance"}
    for pattern in body["chart_patterns"]:
        assert pattern["bias"] in {"bullish", "bearish", "neutral"}
        assert pattern["points"]
        # Only forming/possible patterns are surfaced — completed ones are history.
        assert pattern["status"] == "forming"
    for pattern in body["harmonic_patterns"]:
        assert pattern["bias"] in {"bullish", "bearish"}
        assert pattern["status"] == "forming"
        assert pattern["prz_low"] <= pattern["prz_high"]
    # All EMA periods the platform tracks are exposed as overlays, not just 20/50/200.
    for period in (5, 9, 20, 50, 100, 200):
        assert f"ema_{period}" in body["overlays"]


async def test_symbols_universe_search(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/symbols/universe", params={"q": "bank"})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) > 0
    for entry in body:
        assert "bank" in entry["symbol"].lower() or "bank" in entry["name"].lower()

    resp_all = await client.get("/api/v1/symbols/universe")
    assert resp_all.status_code == 200
    assert len(resp_all.json()) > 0


def test_scan_service_default_provider_is_live_yahoo() -> None:
    from inspect import signature

    from swingscan.services import ScanService

    default = signature(ScanService.__init__).parameters["default_provider"].default
    assert default == "yahoo"
