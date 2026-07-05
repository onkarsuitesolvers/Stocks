"""Scan service — provider fetch + engine run, plus chart assembly.

The service is the single entry point the API and CLI use to "scan a ticker".
It resolves a provider, fetches OHLCV, and runs the scanner engine, or assembles
chart data (candles + indicator overlays + levels) for the symbol page.
"""

from __future__ import annotations

from dataclasses import dataclass

from swingscan.backtest import BacktestConfig, BacktestReport, run_backtest
from swingscan.constants import Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.engine.context import ScanContext
from swingscan.engine.runner import ScanResult, run_symbol
from swingscan.errors import NotFoundError, ProviderUnavailableError
from swingscan.indicators.bundle import IndicatorBundle
from swingscan.providers.base import FetchRequest, ProviderError
from swingscan.providers.registry import get_provider, has_provider, list_providers
from swingscan.scanners.registry import get_scanner


@dataclass
class ChartData:
    frame: OHLCVFrame
    bundle: IndicatorBundle
    context: ScanContext


class ScanService:
    """Coordinates provider fetch and engine execution."""

    def __init__(self, default_provider: str = "synthetic") -> None:
        self._default_provider = default_provider

    def _resolve_provider_id(self, provider_id: str | None) -> str:
        pid = provider_id or self._default_provider
        if not has_provider(pid):
            available = ", ".join(list_providers()) or "none"
            raise NotFoundError(
                f"provider '{pid}' is not registered",
                details={"available_providers": available},
            )
        return pid

    async def _fetch(
        self, ticker: str, provider_id: str | None, timeframe: Timeframe, lookback: int
    ) -> OHLCVFrame:
        pid = self._resolve_provider_id(provider_id)
        provider = get_provider(pid)
        try:
            frame = await provider.fetch(
                FetchRequest(ticker=ticker, timeframe=timeframe, lookback=lookback)
            )
        except ProviderError as exc:
            raise ProviderUnavailableError(str(exc), details={"provider": pid}) from exc
        if frame.is_empty():
            raise NotFoundError(f"no data for {ticker}", details={"provider": pid})
        return frame

    async def scan_ticker(
        self,
        ticker: str,
        *,
        provider_id: str | None = None,
        timeframe: Timeframe = Timeframe.D1,
        lookback: int = 400,
        scanner_ids: list[str] | None = None,
        min_score: int = 0,
        multi_timeframe: bool = False,
        ml_rank: bool = False,
    ) -> ScanResult:
        """Fetch a ticker and run the scanner engine, filtering by min score."""
        frame = await self._fetch(ticker, provider_id, timeframe, lookback)
        scanners = [get_scanner(sid) for sid in scanner_ids] if scanner_ids else None
        result = run_symbol(
            ticker,
            frame,
            timeframe,
            scanners=scanners,
            multi_timeframe=multi_timeframe,
            ml_rank=ml_rank,
        )
        if min_score > 0:
            result.signals = [s for s in result.signals if s.composite_score >= min_score]
        return result

    async def backtest_ticker(
        self,
        ticker: str,
        *,
        provider_id: str | None = None,
        timeframe: Timeframe = Timeframe.D1,
        lookback: int = 800,
        scanner_ids: list[str] | None = None,
        config: BacktestConfig | None = None,
    ) -> BacktestReport:
        """Fetch a ticker and run the backtester over its history."""
        frame = await self._fetch(ticker, provider_id, timeframe, lookback)
        scanners = [get_scanner(sid) for sid in scanner_ids] if scanner_ids else None
        return run_backtest(frame, ticker, config, timeframe=timeframe, scanners=scanners)

    async def get_chart(
        self,
        ticker: str,
        *,
        provider_id: str | None = None,
        timeframe: Timeframe = Timeframe.D1,
        lookback: int = 400,
    ) -> ChartData:
        """Fetch a ticker and build indicator overlays for charting."""
        frame = await self._fetch(ticker, provider_id, timeframe, lookback)
        ctx = ScanContext.build(ticker, frame, timeframe)
        return ChartData(frame=frame, bundle=ctx.bundle, context=ctx)


__all__ = ["ChartData", "ScanService"]
