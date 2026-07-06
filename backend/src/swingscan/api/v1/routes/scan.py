"""Scan endpoints — list scanners and run a scan on a ticker."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from swingscan.api.v1.schemas.scan import (
    ScannerInfo,
    ScanRequest,
    ScanResponse,
    signal_to_out,
)
from swingscan.constants import Timeframe
from swingscan.errors import ValidationFailedError
from swingscan.scanners.registry import list_scanners
from swingscan.services import ScanService

router = APIRouter(prefix="/scan", tags=["scan"])


def _parse_timeframe(value: str) -> Timeframe:
    try:
        return Timeframe(value)
    except ValueError as exc:
        valid = ", ".join(t.value for t in Timeframe)
        raise ValidationFailedError(
            f"invalid timeframe '{value}'", details={"valid": valid}
        ) from exc


@router.get("/scanners", response_model=list[ScannerInfo], summary="List registered scanners")
async def scanners() -> list[ScannerInfo]:
    return [
        ScannerInfo(
            id=s.id,
            category=s.category.value,
            version=s.version,
            lookback_bars=s.lookback_bars,
        )
        for s in sorted(list_scanners(), key=lambda s: (s.category.value, s.id))
    ]


@router.post("/run", response_model=ScanResponse, summary="Run a scan on a ticker")
async def run_scan(body: ScanRequest) -> ScanResponse:
    service = ScanService()
    result = await service.scan_ticker(
        body.ticker.upper(),
        provider_id=body.provider,
        timeframe=_parse_timeframe(body.timeframe),
        lookback=body.lookback,
        scanner_ids=body.scanner_ids,
        min_score=body.min_score,
        multi_timeframe=body.multi_timeframe,
        ml_rank=body.ml_rank,
    )
    return ScanResponse(
        symbol=result.symbol,
        timeframe=result.timeframe.value,
        signal_count=len(result.signals),
        signals=[signal_to_out(s) for s in result.signals],
        errors=result.errors,
    )


@router.get("/run/{ticker}", response_model=ScanResponse, summary="Run a scan (GET convenience)")
async def run_scan_get(
    ticker: str,
    provider: Annotated[str | None, Query()] = None,
    timeframe: Annotated[str, Query()] = "1d",
    lookback: Annotated[int, Query(ge=60, le=5000)] = 400,
    min_score: Annotated[int, Query(ge=0, le=100)] = 0,
) -> ScanResponse:
    service = ScanService()
    result = await service.scan_ticker(
        ticker.upper(),
        provider_id=provider,
        timeframe=_parse_timeframe(timeframe),
        lookback=lookback,
        min_score=min_score,
    )
    return ScanResponse(
        symbol=result.symbol,
        timeframe=result.timeframe.value,
        signal_count=len(result.signals),
        signals=[signal_to_out(s) for s in result.signals],
        errors=result.errors,
    )


__all__ = ["router"]
