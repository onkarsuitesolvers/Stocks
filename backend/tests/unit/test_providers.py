"""Tests for market-data providers and the registry."""

from __future__ import annotations

import pandas as pd
import pytest

from swingscan.constants import Timeframe
from swingscan.domain.ohlcv import Bar, OHLCVFrame
from swingscan.providers import registry
from swingscan.providers.base import FetchRequest, ProviderUnavailable
from swingscan.providers.csv_provider import CSVProvider
from swingscan.providers.synthetic import SyntheticProvider, clear_scripted, register_scripted


@pytest.fixture(autouse=True)
def _clean_registry():
    registry.clear_registry()
    clear_scripted()
    yield
    registry.clear_registry()
    clear_scripted()


async def test_synthetic_is_deterministic() -> None:
    provider = SyntheticProvider()
    a = await provider.fetch_daily("RELIANCE", lookback=300)
    b = await provider.fetch_daily("RELIANCE", lookback=300)
    assert len(a) == 300
    pd.testing.assert_frame_equal(a.df, b.df)


async def test_synthetic_differs_by_ticker() -> None:
    provider = SyntheticProvider()
    a = await provider.fetch_daily("AAA", lookback=200)
    b = await provider.fetch_daily("BBB", lookback=200)
    assert not a.close.equals(b.close)


async def test_synthetic_passes_ohlcv_validation() -> None:
    provider = SyntheticProvider()
    frame = await provider.fetch_daily("TCS", lookback=500)
    # Reconstructing through validation must not raise.
    OHLCVFrame.from_dataframe(frame.df)
    assert (frame.high >= frame.low).all()


async def test_scripted_series_is_returned_exactly() -> None:
    bars = [
        Bar(pd.Timestamp("2024-01-01", tz="UTC"), 10, 11, 9, 10, 100),
        Bar(pd.Timestamp("2024-01-02", tz="UTC"), 10, 12, 10, 11, 120),
    ]
    register_scripted("FOO", OHLCVFrame.from_bars(bars))
    provider = SyntheticProvider()
    frame = await provider.fetch(FetchRequest("FOO"))
    assert len(frame) == 2
    assert frame.close.iloc[-1] == 11


async def test_registry_register_and_resolve() -> None:
    provider = SyntheticProvider()
    registry.register_provider(provider)
    assert registry.has_provider("synthetic")
    assert registry.get_provider("synthetic") is provider
    assert "synthetic" in registry.list_providers()


async def test_csv_provider_reads_file(tmp_path) -> None:
    csv = tmp_path / "XYZ.csv"
    csv.write_text(
        "date,open,high,low,close,volume\n"
        "2024-01-01,10,11,9,10.5,1000\n"
        "2024-01-02,10.5,12,10,11.5,1200\n"
    )
    provider = CSVProvider(tmp_path)
    frame = await provider.fetch(FetchRequest("XYZ"))
    assert len(frame) == 2
    assert frame.close.iloc[-1] == 11.5


async def test_csv_provider_missing_file_raises(tmp_path) -> None:
    provider = CSVProvider(tmp_path)
    with pytest.raises(ProviderUnavailable):
        await provider.fetch(FetchRequest("NOPE"))


async def test_synthetic_supports_multiple_timeframes() -> None:
    provider = SyntheticProvider()
    assert provider.supports(Timeframe.W1)
    weekly = await provider.fetch(FetchRequest("ZZ", timeframe=Timeframe.W1, lookback=100))
    assert len(weekly) == 100
