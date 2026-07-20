"""Symbol endpoints — chart data (candles + overlays + levels) and indicators."""

from __future__ import annotations

from typing import Annotated

import pandas as pd
from fastapi import APIRouter, Query
from pydantic import BaseModel

from swingscan.api.v1.schemas.analysis import (
    ChartPatternOut,
    HarmonicPatternOut,
    HorizontalLevelOut,
    PointOut,
    SymbolAnalysisResponse,
    TrendlineOut,
    TrendSummaryOut,
)
from swingscan.api.v1.schemas.scan import ChartResponse
from swingscan.constants import EMA_PERIODS, Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.errors import ValidationFailedError
from swingscan.services import AnalysisData, ChartData, ScanService
from swingscan.ta.chart_patterns import ChartPattern
from swingscan.ta.harmonics import HarmonicPattern, HarmonicStatus
from swingscan.ta.trendlines import Trendline
from swingscan.universe.symbols import search_universe

router = APIRouter(prefix="/symbols", tags=["symbols"])


class UniverseSymbolOut(BaseModel):
    symbol: str
    name: str
    sector: str


@router.get(
    "/universe",
    response_model=list[UniverseSymbolOut],
    summary="Search the curated symbol universe (for stock-picker dropdowns)",
)
async def universe(
    query: Annotated[str, Query(alias="q")] = "",
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> list[UniverseSymbolOut]:
    return [
        UniverseSymbolOut(symbol=u.symbol, name=u.name, sector=u.sector)
        for u in search_universe(query, limit)
    ]


def _parse_timeframe(value: str) -> Timeframe:
    try:
        return Timeframe(value)
    except ValueError as exc:
        raise ValidationFailedError(f"invalid timeframe '{value}'") from exc


def _series_to_list(series: pd.Series) -> list[float | None]:
    return [None if pd.isna(v) else round(float(v), 4) for v in series]


def _build_chart_response(ticker: str, tf: Timeframe, chart: ChartData) -> ChartResponse:
    frame = chart.frame
    bundle = chart.bundle

    candles: list[dict[str, float | str]] = [
        {
            "ts": ts.isoformat(),
            "o": round(float(o), 4),
            "h": round(float(h), 4),
            "l": round(float(low), 4),
            "c": round(float(c), 4),
            "v": float(vol),
        }
        for ts, o, h, low, c, vol in zip(
            frame.index,
            frame.open,
            frame.high,
            frame.low,
            frame.close,
            frame.volume,
            strict=True,
        )
    ]

    overlays: dict[str, list[float | None]] = {
        f"ema_{p}": _series_to_list(bundle.ema[p]) for p in EMA_PERIODS if p in bundle.ema
    }
    overlays["bb_upper"] = _series_to_list(bundle.bollinger.upper)
    overlays["bb_middle"] = _series_to_list(bundle.bollinger.middle)
    overlays["bb_lower"] = _series_to_list(bundle.bollinger.lower)
    overlays["vwap"] = _series_to_list(bundle.vwap)
    overlays["rsi"] = _series_to_list(bundle.rsi)
    overlays["macd"] = _series_to_list(bundle.macd.macd)
    overlays["macd_signal"] = _series_to_list(bundle.macd.signal)
    overlays["macd_hist"] = _series_to_list(bundle.macd.histogram)

    levels = [
        {
            "price": lvl.price,
            "touches": lvl.touches,
            "strength": lvl.strength,
        }
        for lvl in chart.context.levels[:10]
    ]

    return ChartResponse(
        symbol=ticker,
        timeframe=tf.value,
        candles=candles,
        overlays=overlays,
        levels=levels,
        indicators=bundle.snapshot(),
    )


@router.get("/{ticker}/chart", response_model=ChartResponse, summary="Chart data with overlays")
async def chart(
    ticker: str,
    provider: Annotated[str | None, Query()] = None,
    timeframe: Annotated[str, Query()] = "1d",
    lookback: Annotated[int, Query(ge=60, le=5000)] = 400,
) -> ChartResponse:
    tf = _parse_timeframe(timeframe)
    service = ScanService()
    chart_data = await service.get_chart(
        ticker.upper(), provider_id=provider, timeframe=tf, lookback=lookback
    )
    return _build_chart_response(ticker.upper(), tf, chart_data)


def _point(frame: OHLCVFrame, label: str, index: int, price: float) -> PointOut:
    safe_index = max(0, min(index, len(frame) - 1))
    return PointOut(label=label, ts=frame.index[safe_index].isoformat(), index=index, price=price)


def _trendline_out(frame: OHLCVFrame, kind: str, line: Trendline) -> TrendlineOut:
    return TrendlineOut(
        kind=kind,
        slope=round(line.slope, 6),
        r_squared=line.r_squared,
        touches=line.touches,
        start=_point(frame, kind, line.first_index, round(line.value_at(line.first_index), 4)),
        end=_point(frame, kind, line.last_index, round(line.value_at(line.last_index), 4)),
    )


def _chart_pattern_out(frame: OHLCVFrame, pattern: ChartPattern) -> ChartPatternOut:
    return ChartPatternOut(
        name=pattern.name,
        bias=pattern.bias.value,
        status=pattern.status,
        points=[_point(frame, p.label, p.index, p.price) for p in pattern.points],
        neckline=pattern.neckline,
        target=pattern.target,
        description=pattern.description,
    )


def _harmonic_pattern_out(frame: OHLCVFrame, pattern: HarmonicPattern) -> HarmonicPatternOut:
    return HarmonicPatternOut(
        name=pattern.name,
        bias=pattern.bias.value,
        status=pattern.status.value,
        points=[_point(frame, p.label, p.index, p.price) for p in pattern.points],
        ratios=pattern.ratios,
        prz_low=pattern.prz_low,
        prz_high=pattern.prz_high,
        description=pattern.description,
    )


def _trend_summary(data: AnalysisData) -> TrendSummaryOut:
    bundle = data.bundle
    close = data.context.last_close

    def latest(series: pd.Series) -> float | None:
        value = series.iloc[-1]
        return None if pd.isna(value) else round(float(value), 4)

    ema20 = latest(bundle.ema[20])
    ema50 = latest(bundle.ema[50])
    ema200 = latest(bundle.ema[200])
    adx = latest(bundle.adx)

    direction = "sideways"
    if ema20 is not None and ema50 is not None and ema200 is not None:
        if close > ema20 > ema50 > ema200:
            direction = "uptrend"
        elif close < ema20 < ema50 < ema200:
            direction = "downtrend"

    trending = adx is not None and adx >= 25
    notes = (
        f"ADX {adx:.1f} — {'trending' if trending else 'range-bound'} market"
        if adx is not None
        else "ADX unavailable (insufficient history)"
    )
    return TrendSummaryOut(
        direction=direction, ema20=ema20, ema50=ema50, ema200=ema200, adx=adx, notes=notes
    )


def _build_analysis_response(
    ticker: str, tf: Timeframe, data: AnalysisData
) -> SymbolAnalysisResponse:
    frame = data.frame
    bundle = data.bundle

    candles = [
        {
            "ts": ts.isoformat(),
            "o": round(float(o), 4),
            "h": round(float(h), 4),
            "l": round(float(low), 4),
            "c": round(float(c), 4),
            "v": float(vol),
        }
        for ts, o, h, low, c, vol in zip(
            frame.index, frame.open, frame.high, frame.low, frame.close, frame.volume, strict=True
        )
    ]

    overlays: dict[str, list[float | None]] = {
        f"ema_{p}": _series_to_list(bundle.ema[p]) for p in EMA_PERIODS if p in bundle.ema
    }
    overlays["bb_upper"] = _series_to_list(bundle.bollinger.upper)
    overlays["bb_lower"] = _series_to_list(bundle.bollinger.lower)

    trendlines: list[TrendlineOut] = []
    if data.resistance_trendline is not None:
        trendlines.append(_trendline_out(frame, "resistance", data.resistance_trendline))
    if data.support_trendline is not None:
        trendlines.append(_trendline_out(frame, "support", data.support_trendline))

    last_close = data.context.last_close
    support_resistance = [
        HorizontalLevelOut(
            kind="resistance" if lvl.price > last_close else "support",
            price=lvl.price,
            touches=lvl.touches,
            strength=lvl.strength,
        )
        for lvl in data.context.levels[:12]
    ]

    return SymbolAnalysisResponse(
        symbol=ticker,
        timeframe=tf.value,
        provider=data.provider_id,
        as_of=frame.index[-1].isoformat(),
        last_price=round(last_close, 4),
        candles=candles,
        overlays=overlays,
        trend=_trend_summary(data),
        trendlines=trendlines,
        support_resistance=support_resistance,
        # Only forming/possible patterns are shown — a completed pattern is
        # history, not something still tradeable on the chart today.
        chart_patterns=[
            _chart_pattern_out(frame, p) for p in data.chart_patterns if p.status == "forming"
        ],
        harmonic_patterns=[
            _harmonic_pattern_out(frame, p)
            for p in data.harmonic_patterns
            if p.status is HarmonicStatus.FORMING
        ],
    )


@router.get(
    "/{ticker}/analysis",
    response_model=SymbolAnalysisResponse,
    summary="Trend, trendlines, support/resistance, chart & harmonic patterns",
)
async def analysis(
    ticker: str,
    provider: Annotated[str | None, Query()] = None,
    timeframe: Annotated[str, Query()] = "1d",
    lookback: Annotated[int, Query(ge=120, le=5000)] = 300,
) -> SymbolAnalysisResponse:
    tf = _parse_timeframe(timeframe)
    service = ScanService()
    data = await service.get_analysis(
        ticker.upper(), provider_id=provider, timeframe=tf, lookback=lookback
    )
    return _build_analysis_response(ticker.upper(), tf, data)


@router.get("/{ticker}/indicators", summary="Latest indicator snapshot")
async def indicators(
    ticker: str,
    provider: Annotated[str | None, Query()] = None,
    timeframe: Annotated[str, Query()] = "1d",
    lookback: Annotated[int, Query(ge=60, le=5000)] = 400,
) -> dict[str, float]:
    tf = _parse_timeframe(timeframe)
    service = ScanService()
    chart_data = await service.get_chart(
        ticker.upper(), provider_id=provider, timeframe=tf, lookback=lookback
    )
    return chart_data.bundle.snapshot()


__all__ = ["router"]
