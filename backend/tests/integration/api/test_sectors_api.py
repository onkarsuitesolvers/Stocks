"""Integration test for the sector rotation endpoint."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration


async def test_sector_rotation(client: AsyncClient) -> None:
    resp = await client.get(
        "/api/v1/sectors/rotation",
        params={"provider": "synthetic", "weeks": 2, "top_sectors": 3, "top_stocks": 3},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["weeks"] == 2
    rankings = body["rankings"]
    assert 0 < len(rankings) <= 3
    momentums = [r["avg_momentum_pct"] for r in rankings]
    assert momentums == sorted(momentums, reverse=True)
    for ranking in rankings:
        assert len(ranking["top_stocks"]) <= 3
        for stock in ranking["top_stocks"]:
            assert "symbol" in stock
            assert "score" in stock
