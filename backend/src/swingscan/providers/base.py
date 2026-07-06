"""Provider abstraction.

An :class:`OHLCVProvider` fetches price history for a ticker at a timeframe and
returns a validated :class:`~swingscan.domain.ohlcv.OHLCVFrame`. Providers are
async because the real ones are network-bound; the synthetic provider is async
too so the calling code is uniform.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass

import pandas as pd

from swingscan.constants import Timeframe
from swingscan.domain.ohlcv import OHLCVFrame


@dataclass(frozen=True)
class FetchRequest:
    """A normalized request for price history."""

    ticker: str
    timeframe: Timeframe = Timeframe.D1
    start: pd.Timestamp | None = None
    end: pd.Timestamp | None = None
    lookback: int | None = None  # number of bars back from ``end`` (or now)


class ProviderError(RuntimeError):
    """Base class for provider failures."""


class ProviderRateLimited(ProviderError):
    """The provider rate-limited the request."""


class ProviderUnavailable(ProviderError):
    """The provider could not be reached or returned no usable data."""


class OHLCVProvider(abc.ABC):
    """Abstract base for all market-data providers."""

    #: Stable provider id used in attribution and configuration.
    id: str = "base"

    #: Timeframes this provider can serve.
    supported_timeframes: frozenset[Timeframe] = frozenset({Timeframe.D1})

    @abc.abstractmethod
    async def fetch(self, request: FetchRequest) -> OHLCVFrame:
        """Fetch OHLCV for the request. Must return a validated frame."""
        raise NotImplementedError

    async def fetch_daily(self, ticker: str, *, lookback: int = 500) -> OHLCVFrame:
        """Convenience for the common daily-bars-back case."""
        return await self.fetch(
            FetchRequest(ticker=ticker, timeframe=Timeframe.D1, lookback=lookback)
        )

    def supports(self, timeframe: Timeframe) -> bool:
        return timeframe in self.supported_timeframes


__all__ = [
    "FetchRequest",
    "OHLCVProvider",
    "ProviderError",
    "ProviderRateLimited",
    "ProviderUnavailable",
]
