"""Version 1 of the public API — symbols, scan, patterns, sectors, backtests."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from swingscan.api.v1.routes import backtest, patterns, scan, screeners, sectors, symbols

router = APIRouter()
router.include_router(scan.router)
router.include_router(symbols.router)
router.include_router(backtest.router)
router.include_router(patterns.router)
router.include_router(sectors.router)
router.include_router(screeners.router)


class MetaResponse(BaseModel):
    version: str
    resource_groups: list[str]


# The resource groups actually implemented under this router.
_RESOURCE_GROUPS = ["symbols", "scan", "patterns", "sectors", "backtests", "screeners"]


@router.get("/meta", response_model=MetaResponse, tags=["meta"], summary="API surface metadata")
async def meta() -> MetaResponse:
    return MetaResponse(version="v1", resource_groups=_RESOURCE_GROUPS)


__all__ = ["router"]
