"""CSV-backed provider.

Loads OHLCV from CSV files in a directory, one file per ticker
(``<TICKER>.csv``). Useful for golden-fixture backtests and offline development
with real historical data. Expects columns: ``date/timestamp, open, high, low,
close, volume`` (case-insensitive).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from swingscan.constants import Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.providers.base import FetchRequest, OHLCVProvider, ProviderUnavailable

_DATE_ALIASES = ("ts", "date", "datetime", "timestamp", "time")


class CSVProvider(OHLCVProvider):
    """Serve OHLCV from ``<dir>/<TICKER>.csv`` files."""

    id = "csv"
    supported_timeframes = frozenset({Timeframe.D1})

    def __init__(self, directory: str | Path) -> None:
        self._dir = Path(directory)

    async def fetch(self, request: FetchRequest) -> OHLCVFrame:
        path = self._dir / f"{request.ticker.upper()}.csv"
        if not path.exists():
            raise ProviderUnavailable(f"no CSV for {request.ticker} at {path}")

        df = pd.read_csv(path)
        df.columns = [c.strip().lower() for c in df.columns]

        date_col = next((c for c in _DATE_ALIASES if c in df.columns), None)
        if date_col is None:
            raise ProviderUnavailable(f"no date column in {path.name}")

        df[date_col] = pd.to_datetime(df[date_col], utc=True)
        df = df.set_index(date_col)
        frame = OHLCVFrame.from_dataframe(df)

        if request.lookback:
            frame = frame.tail(request.lookback)
        return frame


__all__ = ["CSVProvider"]
