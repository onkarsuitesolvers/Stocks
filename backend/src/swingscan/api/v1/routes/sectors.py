"""Sector rotation endpoint — which sectors (and stocks) are showing the
strongest recent momentum, as a proxy for likely outperformance over the next
1-2 weeks."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from swingscan.api.v1.schemas.sectors import (
    SectorRankingOut,
    SectorRotationResponse,
    SectorStockOut,
)
from swingscan.constants import Timeframe
from swingscan.errors import ValidationFailedError
from swingscan.services import ScanService

router = APIRouter(prefix="/sectors", tags=["sectors"])


def _parse_timeframe(value: str) -> Timeframe:
    try:
        return Timeframe(value)
    except ValueError as exc:
        raise ValidationFailedError(f"invalid timeframe '{value}'") from exc


@router.get(
    "/rotation",
    response_model=SectorRotationResponse,
    summary="Rank sectors and their top stocks by trailing momentum",
)
async def rotation(
    provider: Annotated[str | None, Query()] = None,
    timeframe: Annotated[str, Query()] = "1d",
    weeks: Annotated[int, Query(ge=1, le=8)] = 2,
    top_sectors: Annotated[int, Query(ge=1, le=15)] = 5,
    top_stocks: Annotated[int, Query(ge=1, le=10)] = 5,
) -> SectorRotationResponse:
    service = ScanService()
    rankings, errors = await service.sector_rotation(
        provider_id=provider,
        timeframe=_parse_timeframe(timeframe),
        weeks=weeks,
        top_sectors=top_sectors,
        top_stocks_per_sector=top_stocks,
    )
    return SectorRotationResponse(
        weeks=weeks,
        rankings=[
            SectorRankingOut(
                sector=r.sector,
                avg_momentum_pct=r.avg_momentum_pct,
                top_stocks=[
                    SectorStockOut(
                        symbol=s.symbol,
                        name=s.name,
                        momentum_pct=s.momentum_pct,
                        last_price=s.last_price,
                        score=s.score,
                    )
                    for s in r.top_stocks
                ],
            )
            for r in rankings
        ],
        errors=errors,
    )


__all__ = ["router"]
