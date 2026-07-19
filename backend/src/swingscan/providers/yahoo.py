"""Yahoo Finance provider.

Uses Yahoo's public chart JSON endpoint (no API key). This is a best-effort
network provider; when the network is unavailable or Yahoo throttles, it raises
:class:`ProviderUnavailable`/:class:`ProviderRateLimited` so the caller can fall
back to another provider. No third-party SDK — just httpx against the documented
chart API.
"""

from __future__ import annotations

from typing import Any

import httpx
import pandas as pd

from swingscan.constants import Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.providers.base import (
    FetchRequest,
    OHLCVProvider,
    ProviderRateLimited,
    ProviderUnavailable,
)

_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"

_INTERVAL = {
    Timeframe.D1: "1d",
    Timeframe.W1: "1wk",
    Timeframe.MO1: "1mo",
    Timeframe.H1: "60m",
    Timeframe.M15: "15m",
}

_RANGE_FOR_LOOKBACK = [
    (60, "3mo"),
    (130, "6mo"),
    (260, "1y"),
    (520, "2y"),
    (1300, "5y"),
    (2600, "10y"),
]

# Bare tickers (no exchange suffix) are ambiguous on Yahoo — "RELIANCE" 404s
# where "RELIANCE.NS" resolves. This platform defaults to the Indian exchanges
# (see ScanSettings.exchanges), so unsuffixed symbols are tried against NSE
# then BSE before giving up.
_INDIA_SUFFIXES = (".NS", ".BO")


class YahooProvider(OHLCVProvider):
    """Fetch OHLCV from Yahoo Finance's public chart endpoint."""

    id = "yahoo"
    supported_timeframes = frozenset(
        {Timeframe.D1, Timeframe.W1, Timeframe.MO1, Timeframe.H1, Timeframe.M15}
    )

    def __init__(self, *, timeout: float = 10.0, client: httpx.AsyncClient | None = None) -> None:
        self._timeout = timeout
        self._client = client

    def _range_for(self, lookback: int | None) -> str:
        target = lookback or 500
        for limit, rng in _RANGE_FOR_LOOKBACK:
            if target <= limit:
                return rng
        return "max"

    async def fetch(self, request: FetchRequest) -> OHLCVFrame:
        interval = _INTERVAL.get(request.timeframe)
        if interval is None:
            raise ProviderUnavailable(f"yahoo does not support {request.timeframe}")

        params = {
            "interval": interval,
            "range": self._range_for(request.lookback),
            "includeAdjustedClose": "true",
        }

        candidates = self._candidate_symbols(request.ticker)
        for symbol in candidates:
            url = _CHART_URL.format(symbol=symbol)
            try:
                data = await self._get_json(url, params)
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 429:
                    raise ProviderRateLimited("yahoo rate limited") from exc
                if exc.response.status_code == 404 and symbol != candidates[-1]:
                    continue
                if exc.response.status_code == 404:
                    tried = ", ".join(candidates)
                    raise ProviderUnavailable(
                        f"yahoo has no symbol for '{request.ticker}' (tried {tried})"
                    ) from exc
                raise ProviderUnavailable(f"yahoo http {exc.response.status_code}") from exc
            except httpx.HTTPError as exc:
                raise ProviderUnavailable(f"yahoo network error: {exc}") from exc

            frame = _parse_chart(data)
            if request.lookback:
                frame = frame.tail(request.lookback)
            return frame

        raise ProviderUnavailable(f"yahoo has no symbol for '{request.ticker}'")

    def _candidate_symbols(self, ticker: str) -> list[str]:
        """Symbols to try in order, e.g. RELIANCE -> RELIANCE, RELIANCE.NS, RELIANCE.BO."""
        if "." in ticker or "^" in ticker or "=" in ticker:
            return [ticker]
        return [ticker, *(f"{ticker}{suffix}" for suffix in _INDIA_SUFFIXES)]

    async def _get_json(self, url: str, params: dict[str, str]) -> dict[str, Any]:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; SwingScan/0.1)"}
        if self._client is not None:
            resp = await self._client.get(url, params=params, headers=headers)
            resp.raise_for_status()
            return resp.json()  # type: ignore[no-any-return]
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.get(url, params=params, headers=headers)
            resp.raise_for_status()
            return resp.json()  # type: ignore[no-any-return]


def _parse_chart(data: dict[str, Any]) -> OHLCVFrame:
    """Parse Yahoo's chart JSON into an OHLCVFrame."""
    try:
        result = data["chart"]["result"][0]
        timestamps = result["timestamp"]
        quote = result["indicators"]["quote"][0]
    except (KeyError, IndexError, TypeError) as exc:
        raise ProviderUnavailable("yahoo returned no usable data") from exc

    index = pd.to_datetime(timestamps, unit="s", utc=True)
    df = pd.DataFrame(
        {
            "open": quote.get("open"),
            "high": quote.get("high"),
            "low": quote.get("low"),
            "close": quote.get("close"),
            "volume": quote.get("volume"),
        },
        index=index,
    )
    # Yahoo emits nulls for holidays/gaps — drop incomplete rows before validating.
    df = df.dropna(how="any")
    if df.empty:
        raise ProviderUnavailable("yahoo returned only empty rows")
    return OHLCVFrame.from_dataframe(df)


__all__ = ["YahooProvider"]
