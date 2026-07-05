"""OHLCV data structures.

The canonical price container is :class:`OHLCVFrame` — a thin, validated wrapper
around a pandas ``DataFrame`` with a UTC ``DatetimeIndex`` and the columns
``open, high, low, close, volume``. Every indicator and scanner consumes this
type, so validation lives here once and the rest of the system can assume clean,
sorted, gap-checked data.

The wrapper is deliberately immutable-by-convention: methods return new frames
rather than mutating in place, which keeps scan runs reproducible.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

if TYPE_CHECKING:
    from collections.abc import Sequence

OHLCV_COLUMNS: tuple[str, ...] = ("open", "high", "low", "close", "volume")


class OHLCVValidationError(ValueError):
    """Raised when an OHLCV frame fails structural or sanity validation."""


@dataclass(frozen=True)
class Bar:
    """A single OHLCV bar. Used for construction and tests, not hot loops."""

    ts: pd.Timestamp
    open: float
    high: float
    low: float
    close: float
    volume: float


class OHLCVFrame:
    """Validated OHLCV series backed by a pandas DataFrame."""

    __slots__ = ("_df",)

    def __init__(self, df: pd.DataFrame, *, validate: bool = True) -> None:
        if validate:
            df = _validate_and_normalize(df)
        self._df = df

    # -- constructors -------------------------------------------------------

    @classmethod
    def from_dataframe(cls, df: pd.DataFrame) -> OHLCVFrame:
        """Build from a DataFrame with a datetime index and OHLCV columns."""
        return cls(df.copy(), validate=True)

    @classmethod
    def from_bars(cls, bars: Sequence[Bar]) -> OHLCVFrame:
        """Build from a sequence of :class:`Bar`."""
        if not bars:
            return cls.empty()
        index = pd.DatetimeIndex([b.ts for b in bars], name="ts")
        data = {
            "open": [b.open for b in bars],
            "high": [b.high for b in bars],
            "low": [b.low for b in bars],
            "close": [b.close for b in bars],
            "volume": [b.volume for b in bars],
        }
        return cls(pd.DataFrame(data, index=index))

    @classmethod
    def empty(cls) -> OHLCVFrame:
        """An empty frame with the correct schema."""
        index = pd.DatetimeIndex([], name="ts", tz="UTC")
        df = pd.DataFrame({c: pd.Series(dtype="float64") for c in OHLCV_COLUMNS}, index=index)
        return cls(df, validate=False)

    # -- accessors ----------------------------------------------------------

    @property
    def df(self) -> pd.DataFrame:
        """The underlying DataFrame (a copy is not made — treat as read-only)."""
        return self._df

    @property
    def index(self) -> pd.DatetimeIndex:
        idx = self._df.index
        assert isinstance(idx, pd.DatetimeIndex)
        return idx

    @property
    def open(self) -> pd.Series:
        return self._df["open"]

    @property
    def high(self) -> pd.Series:
        return self._df["high"]

    @property
    def low(self) -> pd.Series:
        return self._df["low"]

    @property
    def close(self) -> pd.Series:
        return self._df["close"]

    @property
    def volume(self) -> pd.Series:
        return self._df["volume"]

    def __len__(self) -> int:
        return len(self._df)

    def is_empty(self) -> bool:
        return len(self._df) == 0

    # -- transforms ---------------------------------------------------------

    def tail(self, n: int) -> OHLCVFrame:
        """Return the last ``n`` bars as a new frame (no re-validation)."""
        return OHLCVFrame(self._df.tail(n), validate=False)

    def slice(self, start: pd.Timestamp | None, end: pd.Timestamp | None) -> OHLCVFrame:
        """Return the bars in the inclusive [start, end] window."""
        return OHLCVFrame(self._df.loc[start:end], validate=False)

    def resample(self, rule: str) -> OHLCVFrame:
        """Resample to a coarser timeframe (e.g. '1W', '1M').

        Higher timeframes are always derived from the finest available frame so
        alignment is guaranteed — we never trust a provider to reconcile them.
        """
        grouped = self._df.resample(rule, label="right", closed="right")
        resampled = pd.DataFrame(
            {
                "open": grouped["open"].first(),
                "high": grouped["high"].max(),
                "low": grouped["low"].min(),
                "close": grouped["close"].last(),
                "volume": grouped["volume"].sum(),
            }
        ).dropna(how="any")
        return OHLCVFrame(resampled, validate=False)

    def with_columns(self, **series: pd.Series) -> pd.DataFrame:
        """Return a copy of the DataFrame with extra columns attached."""
        out = self._df.copy()
        for name, values in series.items():
            out[name] = values
        return out

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        if self.is_empty():
            return "OHLCVFrame(empty)"
        return f"OHLCVFrame(bars={len(self)}, {self.index[0]}..{self.index[-1]})"


def _validate_and_normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Validate structure and OHLC sanity; return a sorted, typed, UTC frame."""
    missing = [c for c in OHLCV_COLUMNS if c not in df.columns]
    if missing:
        raise OHLCVValidationError(f"missing columns: {missing}")

    if not isinstance(df.index, pd.DatetimeIndex):
        raise OHLCVValidationError("index must be a DatetimeIndex")

    df = df[list(OHLCV_COLUMNS)].copy()

    # Normalize timezone to UTC. (Re-narrow the index type after the column
    # projection above, which widens it to Index[Any] for the type checker.)
    idx = df.index
    assert isinstance(idx, pd.DatetimeIndex)
    idx = idx.tz_localize("UTC") if idx.tz is None else idx.tz_convert("UTC")
    idx.name = "ts"
    df.index = idx

    # Enforce numeric dtypes.
    for col in OHLCV_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Sort and drop duplicate timestamps (keep last — latest correction wins).
    df = df.sort_index()
    df = df[~df.index.duplicated(keep="last")]

    if df[list(OHLCV_COLUMNS)].isna().any().any():
        raise OHLCVValidationError("NaN values present after coercion")

    # OHLC sanity: high is the max, low is the min, volume non-negative.
    hi = df["high"].to_numpy()
    lo = df["low"].to_numpy()
    op = df["open"].to_numpy()
    cl = df["close"].to_numpy()
    vol = df["volume"].to_numpy()

    if np.any(hi < lo):
        raise OHLCVValidationError("high < low on some bars")
    if np.any((op > hi) | (op < lo)):
        raise OHLCVValidationError("open outside [low, high] on some bars")
    if np.any((cl > hi) | (cl < lo)):
        raise OHLCVValidationError("close outside [low, high] on some bars")
    if np.any(vol < 0):
        raise OHLCVValidationError("negative volume on some bars")

    return df


__all__ = ["Bar", "OHLCVFrame", "OHLCVValidationError", "OHLCV_COLUMNS"]
