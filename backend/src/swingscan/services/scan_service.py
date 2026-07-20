"""Scan service — provider fetch + engine run, plus chart assembly.

The service is the single entry point the API and CLI use to "scan a ticker".
It resolves a provider, fetches OHLCV, and runs the scanner engine, or assembles
chart data (candles + indicator overlays + levels) for the symbol page.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

from swingscan.backtest import BacktestConfig, BacktestReport, run_backtest
from swingscan.backtest.pattern_backtest import PatternBacktestReport, backtest_chart_pattern
from swingscan.constants import Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.engine.context import ScanContext
from swingscan.engine.ema_trend import EMATrendMatch, detect_ema_retest
from swingscan.engine.pattern_catalog import get_pattern
from swingscan.engine.pattern_scan import (
    PatternMatch,
    match_candlestick_pattern,
    match_structural_pattern,
    score_structural_pattern,
)
from swingscan.engine.runner import ScanResult, run_symbol
from swingscan.engine.sector_rotation import (
    SectorRanking,
    SymbolMomentum,
    rank_sectors,
    symbol_momentum,
)
from swingscan.errors import NotFoundError, ProviderUnavailableError
from swingscan.indicators.bundle import IndicatorBundle
from swingscan.providers.base import FetchRequest, ProviderError
from swingscan.providers.registry import get_provider, has_provider, list_providers
from swingscan.scanners.registry import get_scanner
from swingscan.ta.chart_patterns import ChartPattern, detect_chart_patterns, fit_recent_trendlines
from swingscan.ta.harmonics import HarmonicPattern, detect_harmonics
from swingscan.ta.trendlines import Trendline
from swingscan.universe.symbols import UNIVERSE, UniverseSymbol

_DEFAULT_SCAN_CONCURRENCY = 8


@dataclass
class ChartData:
    frame: OHLCVFrame
    bundle: IndicatorBundle
    context: ScanContext


@dataclass
class AnalysisData:
    frame: OHLCVFrame
    bundle: IndicatorBundle
    context: ScanContext
    provider_id: str
    resistance_trendline: Trendline | None
    support_trendline: Trendline | None
    chart_patterns: list[ChartPattern]
    harmonic_patterns: list[HarmonicPattern]


class ScanService:
    """Coordinates provider fetch and engine execution."""

    def __init__(self, default_provider: str = "yahoo") -> None:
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

    async def get_analysis(
        self,
        ticker: str,
        *,
        provider_id: str | None = None,
        timeframe: Timeframe = Timeframe.D1,
        lookback: int = 300,
    ) -> AnalysisData:
        """Fetch a ticker and run trend, trendline, S/R, and pattern detection.

        Powers the symbol-analysis view: trendlines + horizontal levels come
        from the shared ``ScanContext`` structural analysis; chart patterns and
        harmonic patterns are detected from the same zigzag pivot sequence.
        """
        pid = self._resolve_provider_id(provider_id)
        frame = await self._fetch(ticker, pid, timeframe, lookback)
        ctx = ScanContext.build(ticker, frame, timeframe)

        tolerance = max(ctx.last_atr * 0.5, ctx.last_close * 0.002)
        resistance, support = fit_recent_trendlines(ctx.pivots, tolerance=tolerance)
        chart_patterns = detect_chart_patterns(
            frame, ctx.pivots, tolerance=tolerance, avg_price=ctx.last_close
        )
        harmonic_patterns = detect_harmonics(ctx.pivots)

        return AnalysisData(
            frame=frame,
            bundle=ctx.bundle,
            context=ctx,
            provider_id=pid,
            resistance_trendline=resistance,
            support_trendline=support,
            chart_patterns=chart_patterns,
            harmonic_patterns=harmonic_patterns,
        )

    async def scan_pattern(
        self,
        pattern_id: str,
        *,
        provider_id: str | None = None,
        timeframe: Timeframe = Timeframe.D1,
        lookback: int = 300,
        min_probability: int = 60,
        limit: int = 25,
        max_concurrency: int = _DEFAULT_SCAN_CONCURRENCY,
    ) -> tuple[list[PatternMatch], dict[str, str]]:
        """Sweep the curated universe for symbols currently matching ``pattern_id``.

        Structural chart patterns are scored with a heuristic (see
        :func:`swingscan.engine.pattern_scan.score_structural_pattern`);
        candlestick patterns are scored by actually running their registered
        scanner and reading back its rule-based composite score.
        """
        pattern_def = get_pattern(pattern_id)
        if pattern_def is None:
            raise NotFoundError(f"unknown pattern '{pattern_id}'")

        pid = self._resolve_provider_id(provider_id)
        semaphore = asyncio.Semaphore(max_concurrency)
        errors: dict[str, str] = {}

        async def scan_one(u: UniverseSymbol) -> PatternMatch | None:
            async with semaphore:
                try:
                    frame = await self._fetch(u.symbol, pid, timeframe, lookback)
                except (ProviderUnavailableError, NotFoundError) as exc:
                    errors[u.symbol] = str(exc)
                    return None
                if len(frame) < 60:
                    return None
                ctx = ScanContext.build(u.symbol, frame, timeframe)

                if pattern_def.kind == "candlestick":
                    probability = match_candlestick_pattern(ctx, pattern_def)
                    if probability is None:
                        return None
                    return PatternMatch(
                        symbol=u.symbol,
                        name=u.name,
                        sector=u.sector,
                        pattern_id=pattern_def.id,
                        bias=pattern_def.bias,
                        status="forming",
                        probability=probability,
                        last_price=round(ctx.last_close, 4),
                        neckline=None,
                        target=None,
                        entry=None,
                        stop=None,
                        description=pattern_def.description,
                        detected_at=ctx.last_ts.isoformat(),
                    )

                pattern = match_structural_pattern(ctx, pattern_def)
                if pattern is None:
                    return None
                probability = score_structural_pattern(ctx, pattern)
                return PatternMatch(
                    symbol=u.symbol,
                    name=u.name,
                    sector=u.sector,
                    pattern_id=pattern_def.id,
                    bias=pattern.bias.value,
                    status=pattern.status,
                    probability=probability,
                    last_price=round(ctx.last_close, 4),
                    neckline=pattern.neckline,
                    target=pattern.target,
                    entry=round(ctx.last_close, 4),
                    stop=pattern.neckline,
                    description=pattern.description,
                    detected_at=ctx.last_ts.isoformat(),
                )

        results = await asyncio.gather(*(scan_one(u) for u in UNIVERSE))
        matches = [m for m in results if m is not None and m.probability >= min_probability]
        matches.sort(key=lambda m: m.probability, reverse=True)
        return matches[:limit], errors

    async def scan_ema_trend(
        self,
        *,
        ema_period: int = 21,
        provider_id: str | None = None,
        timeframe: Timeframe = Timeframe.D1,
        lookback: int = 300,
        min_probability: int = 50,
        limit: int = 30,
        max_concurrency: int = _DEFAULT_SCAN_CONCURRENCY,
    ) -> tuple[list[EMATrendMatch], dict[str, str]]:
        """Sweep the curated universe for uptrend pullbacks to ``ema_period``.

        Matches are stocks trading in an established uptrend against the
        given EMA that have just retested it (touched or approached the
        average) and printed a bullish reversal candle there — see
        :func:`swingscan.engine.ema_trend.detect_ema_retest` for the rules.
        """
        pid = self._resolve_provider_id(provider_id)
        semaphore = asyncio.Semaphore(max_concurrency)
        errors: dict[str, str] = {}

        async def scan_one(u: UniverseSymbol) -> EMATrendMatch | None:
            async with semaphore:
                try:
                    frame = await self._fetch(u.symbol, pid, timeframe, lookback)
                except (ProviderUnavailableError, NotFoundError) as exc:
                    errors[u.symbol] = str(exc)
                    return None
                if len(frame) < ema_period + 30:
                    return None
                ctx = ScanContext.build(u.symbol, frame, timeframe)
                setup = detect_ema_retest(ctx, ema_period)
                if setup is None:
                    return None
                return EMATrendMatch(
                    symbol=u.symbol,
                    name=u.name,
                    sector=u.sector,
                    ema_period=setup.ema_period,
                    candle_pattern=setup.candle_pattern,
                    probability=setup.probability,
                    last_price=setup.last_price,
                    ema_value=setup.ema_value,
                    distance_pct=setup.distance_pct,
                    entry=setup.entry,
                    stop=setup.stop,
                    target=setup.target,
                    description=(
                        f"Uptrend pulling back to the {ema_period} EMA with a "
                        f"{setup.candle_pattern.replace('_', ' ')}"
                    ),
                    detected_at=ctx.last_ts.isoformat(),
                )

        results = await asyncio.gather(*(scan_one(u) for u in UNIVERSE))
        matches = [m for m in results if m is not None and m.probability >= min_probability]
        matches.sort(key=lambda m: m.probability, reverse=True)
        return matches[:limit], errors

    async def sector_rotation(
        self,
        *,
        provider_id: str | None = None,
        timeframe: Timeframe = Timeframe.D1,
        weeks: int = 2,
        lookback: int = 90,
        top_sectors: int = 5,
        top_stocks_per_sector: int = 5,
        max_concurrency: int = _DEFAULT_SCAN_CONCURRENCY,
    ) -> tuple[list[SectorRanking], dict[str, str]]:
        """Rank sectors (and their strongest stocks) by trailing momentum.

        A proxy for "money is rotating in here and likely keeps rotating in
        over the next 1-2 weeks" — see
        :mod:`swingscan.engine.sector_rotation` for the exact heuristic.
        """
        pid = self._resolve_provider_id(provider_id)
        trading_days = max(1, weeks * 5)
        semaphore = asyncio.Semaphore(max_concurrency)
        errors: dict[str, str] = {}

        async def one(u: UniverseSymbol) -> SymbolMomentum | None:
            async with semaphore:
                try:
                    frame = await self._fetch(u.symbol, pid, timeframe, lookback)
                except (ProviderUnavailableError, NotFoundError) as exc:
                    errors[u.symbol] = str(exc)
                    return None
                if len(frame) < trading_days + 5:
                    return None
                ctx = ScanContext.build(u.symbol, frame, timeframe)
                return symbol_momentum(
                    ctx, symbol=u.symbol, name=u.name, sector=u.sector, trading_days=trading_days
                )

        results = await asyncio.gather(*(one(u) for u in UNIVERSE))
        momentums = [m for m in results if m is not None]
        rankings = rank_sectors(
            momentums, top_sectors=top_sectors, top_stocks_per_sector=top_stocks_per_sector
        )
        return rankings, errors

    async def backtest_pattern(
        self,
        ticker: str,
        pattern_id: str,
        *,
        provider_id: str | None = None,
        timeframe: Timeframe = Timeframe.D1,
        lookback: int = 800,
        max_hold_bars: int = 20,
        initial_equity: float = 1_000_000.0,
        risk_per_trade_pct: float = 1.0,
    ) -> PatternBacktestReport:
        """Walk-forward backtest a structural chart pattern on one ticker."""
        frame = await self._fetch(ticker, provider_id, timeframe, lookback)
        return backtest_chart_pattern(
            frame,
            ticker,
            pattern_id,
            max_hold_bars=max_hold_bars,
            initial_equity=initial_equity,
            risk_per_trade_pct=risk_per_trade_pct,
        )


__all__ = ["AnalysisData", "ChartData", "ScanService"]
