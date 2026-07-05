"""Deterministic synthetic OHLCV provider.

Generates reproducible price history from a seed derived from the ticker, so the
same ticker always yields the same series. This powers tests, local demos, and
CI without any network access. The generator produces a trending random walk
with regime shifts and realistic intrabar ranges and volume, good enough to
exercise every indicator and scanner.

It also supports *scripted* series so pattern tests can inject an exact shape
(e.g. a double bottom) via :func:`register_scripted`.
"""

from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from swingscan.constants import Timeframe
from swingscan.domain.ohlcv import Bar, OHLCVFrame
from swingscan.providers.base import FetchRequest, OHLCVProvider

# Registry of exact, pre-built series keyed by ticker for deterministic tests.
_scripted: dict[str, OHLCVFrame] = {}


def register_scripted(ticker: str, frame: OHLCVFrame) -> None:
    """Register an exact OHLCV series to be returned for ``ticker``."""
    _scripted[ticker.upper()] = frame


def clear_scripted() -> None:
    _scripted.clear()


class SyntheticProvider(OHLCVProvider):
    """A provider that fabricates deterministic, offline price data."""

    id = "synthetic"
    supported_timeframes = frozenset(
        {Timeframe.D1, Timeframe.W1, Timeframe.MO1, Timeframe.H1, Timeframe.H4, Timeframe.M15}
    )

    def __init__(self, *, base_price: float = 100.0, annual_drift: float = 0.08) -> None:
        self._base_price = base_price
        self._annual_drift = annual_drift

    async def fetch(self, request: FetchRequest) -> OHLCVFrame:
        ticker = request.ticker.upper()
        if ticker in _scripted:
            frame = _scripted[ticker]
            n = request.lookback or len(frame)
            return frame.tail(n)

        n = request.lookback or 500
        return self._generate(ticker, request.timeframe, n, request.end)

    def _generate(
        self,
        ticker: str,
        timeframe: Timeframe,
        n: int,
        end: pd.Timestamp | None,
    ) -> OHLCVFrame:
        seed = int.from_bytes(hashlib.sha256(ticker.encode()).digest()[:4], "big")
        rng = np.random.default_rng(seed)

        # Per-bar drift and volatility scaled to the timeframe.
        bars_per_year = {
            Timeframe.MO1: 12,
            Timeframe.W1: 52,
            Timeframe.D1: 252,
            Timeframe.H4: 252 * 6,
            Timeframe.H1: 252 * 24,
            Timeframe.M15: 252 * 96,
        }.get(timeframe, 252)
        mu = self._annual_drift / bars_per_year
        sigma = 0.20 / np.sqrt(bars_per_year)

        # Introduce a few regime shifts so trends and reversals appear.
        regimes = rng.choice([-1.0, 0.0, 1.0], size=n, p=[0.25, 0.35, 0.40])
        regime_run = _smooth_regime(regimes, rng)

        base = self._base_price * (0.5 + rng.random())
        log_returns = mu * regime_run + sigma * rng.standard_normal(n)
        close = base * np.exp(np.cumsum(log_returns))

        # Build OHLC around the close path with realistic intrabar range.
        intrabar = np.abs(rng.standard_normal(n)) * sigma * close + 0.001 * close
        open_ = np.empty(n)
        open_[0] = close[0] * (1 + 0.001 * rng.standard_normal())
        open_[1:] = close[:-1] * (1 + 0.002 * rng.standard_normal(n - 1))
        high = np.maximum(open_, close) + intrabar * rng.random(n)
        low = np.minimum(open_, close) - intrabar * rng.random(n)

        # Volume: baseline plus spikes correlated with absolute returns.
        base_vol = 1_000_000 * (0.5 + rng.random())
        spike = 1 + 3 * np.abs(log_returns) / (sigma + 1e-9)
        vol = base_vol * spike * (0.7 + 0.6 * rng.random(n))
        vol = np.round(vol).astype(float)

        index = _make_index(timeframe, n, end)
        bars = [
            Bar(
                ts=index[i],
                open=float(open_[i]),
                high=float(high[i]),
                low=float(low[i]),
                close=float(close[i]),
                volume=float(vol[i]),
            )
            for i in range(n)
        ]
        return OHLCVFrame.from_bars(bars)


def _smooth_regime(regimes: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Turn discrete regime picks into persistent runs (trend persistence)."""
    out = np.empty_like(regimes)
    current = regimes[0]
    for i in range(len(regimes)):
        # 92% chance to persist the current regime, else adopt the new pick.
        if rng.random() < 0.92:
            out[i] = current
        else:
            current = regimes[i]
            out[i] = current
    return out


def _make_index(timeframe: Timeframe, n: int, end: pd.Timestamp | None) -> pd.DatetimeIndex:
    end = end or pd.Timestamp("2024-12-31", tz="UTC")
    if end.tzinfo is None:
        end = end.tz_localize("UTC")
    freq = {
        Timeframe.MO1: "1ME",
        Timeframe.W1: "1W",
        Timeframe.D1: "1B",  # business days
        Timeframe.H4: "4h",
        Timeframe.H1: "1h",
        Timeframe.M15: "15min",
    }.get(timeframe, "1B")
    idx = pd.date_range(end=end, periods=n, freq=freq, tz="UTC")
    return idx


__all__ = ["SyntheticProvider", "clear_scripted", "register_scripted"]
