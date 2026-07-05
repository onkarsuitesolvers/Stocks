"""Version 1 of the public API.

Phase 0 wires up the router and a ``/meta`` endpoint that reports which resource
groups are planned. Subsequent phases attach the real routers (symbols, scan,
dashboard, watchlists, portfolios, alerts, backtests, ml, notes, journal,
admin) under this same prefix.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from swingscan.api.v1.routes import backtest, scan, symbols

router = APIRouter()
router.include_router(scan.router)
router.include_router(symbols.router)
router.include_router(backtest.router)


class MetaResponse(BaseModel):
    version: str
    resource_groups: list[str]


# The resource groups defined in docs/03-api-design.md. They are advertised now
# so clients (and our own type generation) can see the planned surface; the
# concrete routers land in their respective phases.
_RESOURCE_GROUPS = [
    "auth",
    "symbols",
    "scan",
    "dashboard",
    "watchlists",
    "portfolios",
    "alerts",
    "backtests",
    "ml",
    "notes",
    "journal",
    "admin",
]


@router.get("/meta", response_model=MetaResponse, tags=["meta"], summary="API surface metadata")
async def meta() -> MetaResponse:
    return MetaResponse(version="v1", resource_groups=_RESOURCE_GROUPS)


__all__ = ["router"]
