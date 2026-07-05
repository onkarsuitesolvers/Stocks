"""Integration test for the backtest endpoint."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration


async def test_backtest_run(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/backtests/run",
        json={"ticker": "RELIANCE", "provider": "synthetic", "lookback": 600, "warmup_bars": 220},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["symbol"] == "RELIANCE"
    metrics = body["metrics"]
    assert "sharpe" in metrics
    assert "profit_factor" in metrics
    assert metrics["max_drawdown_pct"] >= 0
    assert isinstance(body["trades"], list)
    assert len(body["equity_curve"]) > 0
    for trade in body["trades"]:
        assert trade["exit_reason"] in {"stop", "target", "max_hold"}


async def test_backtest_validates_lookback(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/backtests/run",
        json={"ticker": "TCS", "provider": "synthetic", "lookback": 100},
    )
    # lookback below the 250 minimum → 422.
    assert resp.status_code == 422
