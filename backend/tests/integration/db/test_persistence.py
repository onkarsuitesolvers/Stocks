"""Persistence round-trip tests against in-memory SQLite."""

from __future__ import annotations

import asyncio

import pytest

from swingscan.constants import Timeframe
from swingscan.db import Database, SignalRepository
from swingscan.engine.runner import run_symbol
from swingscan.providers.synthetic import SyntheticProvider

pytestmark = pytest.mark.integration


async def _make_db() -> Database:
    db = Database("sqlite+aiosqlite:///:memory:")
    await db.create_all()
    return db


async def test_save_and_query_signals() -> None:
    db = await _make_db()
    provider = SyntheticProvider()

    # Produce a result with at least one signal across a few tickers.
    result = None
    for ticker in ["AAA", "BBB", "CCC", "DDD", "EEE"]:
        frame = await provider.fetch_daily(ticker, lookback=450)
        r = run_symbol(ticker, frame, Timeframe.D1)
        if r.signals:
            result = r
            break
    assert result is not None, "expected a signal to persist"

    async with db.session() as session:
        repo = SignalRepository(session)
        run_id = await repo.save_run(result, git_sha="testsha")
        assert run_id > 0

    async with db.session() as session:
        repo = SignalRepository(session)
        rows = await repo.recent_signals(limit=10)
        assert len(rows) == len(result.signals)
        row = rows[0]
        # JSON structures round-trip.
        assert "entry" in row.levels
        assert isinstance(row.patterns, list)
        assert 0 <= row.composite_score <= 100

    await db.dispose()


async def test_min_score_and_symbol_filter() -> None:
    db = await _make_db()
    provider = SyntheticProvider()
    frame = await provider.fetch_daily("AAA", lookback=450)
    result = run_symbol("AAA", frame, Timeframe.D1)

    async with db.session() as session:
        await SignalRepository(session).save_run(result)

    async with db.session() as session:
        repo = SignalRepository(session)
        high = await repo.recent_signals(min_score=101)  # impossible → empty
        assert high == []
        by_symbol = await repo.recent_signals(symbol="AAA")
        assert all(r.symbol == "AAA" for r in by_symbol)

    await db.dispose()


def test_sync_wrapper_runs() -> None:
    # Ensure the async persistence path executes cleanly under asyncio.run.
    asyncio.run(test_save_and_query_signals())
