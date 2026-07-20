"""Screener endpoints — multi-symbol universe sweeps for a configurable setup.

Currently just the EMA trend-retest screener: uptrending stocks pulling back
to a configurable EMA (default 21) and printing a bullish reversal candle
there.
"""

from __future__ import annotations

from fastapi import APIRouter

from swingscan.api.v1.schemas.screeners import (
    EMATrendMatchOut,
    EMATrendScanRequest,
    EMATrendScanResponse,
)
from swingscan.constants import Timeframe
from swingscan.errors import ValidationFailedError
from swingscan.services import ScanService

router = APIRouter(prefix="/screeners", tags=["screeners"])


def _parse_timeframe(value: str) -> Timeframe:
    try:
        return Timeframe(value)
    except ValueError as exc:
        raise ValidationFailedError(f"invalid timeframe '{value}'") from exc


@router.post(
    "/ema-trend",
    response_model=EMATrendScanResponse,
    summary="Scan the universe for uptrend EMA retests with a bullish candle",
)
async def ema_trend_scan(body: EMATrendScanRequest) -> EMATrendScanResponse:
    service = ScanService()
    matches, errors = await service.scan_ema_trend(
        ema_period=body.ema_period,
        provider_id=body.provider,
        timeframe=_parse_timeframe(body.timeframe),
        lookback=body.lookback,
        min_probability=body.min_probability,
        limit=body.limit,
    )
    return EMATrendScanResponse(
        ema_period=body.ema_period,
        match_count=len(matches),
        matches=[
            EMATrendMatchOut(
                symbol=m.symbol,
                name=m.name,
                sector=m.sector,
                ema_period=m.ema_period,
                candle_pattern=m.candle_pattern,
                probability=m.probability,
                last_price=m.last_price,
                ema_value=m.ema_value,
                distance_pct=m.distance_pct,
                entry=m.entry,
                stop=m.stop,
                target=m.target,
                description=m.description,
                detected_at=m.detected_at,
            )
            for m in matches
        ],
        errors=errors,
    )


__all__ = ["router"]
