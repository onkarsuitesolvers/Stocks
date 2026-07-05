"""Symbol endpoints — chart data (candles + overlays + levels) and indicators."""

from __future__ import annotations

from typing import Annotated

import pandas as pd
from fastapi import APIRouter, Query

from swingscan.api.v1.schemas.scan import ChartResponse
from swingscan.constants import Timeframe
from swingscan.errors import ValidationFailedError
from swingscan.services import ChartData, ScanService

router = APIRouter(prefix="/symbols", tags=["symbols"])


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
        f"ema_{p}": _series_to_list(bundle.ema[p]) for p in (20, 50, 200) if p in bundle.ema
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
