"""Pattern catalog, universe scan, and pattern-specific backtest endpoints.

Powers the scanner page's "browse by pattern" flow: list the pattern catalog,
click one to sweep the curated symbol universe for stocks currently forming
it with high probability, then backtest that pattern on any one stock.
"""

from __future__ import annotations

from fastapi import APIRouter

from swingscan.api.v1.schemas.patterns import (
    PatternBacktestRequest,
    PatternBacktestResponse,
    PatternDefOut,
    PatternMatchOut,
    PatternScanRequest,
    PatternScanResponse,
    PatternTradeOut,
)
from swingscan.constants import Timeframe
from swingscan.engine.pattern_catalog import PATTERN_CATALOG, get_pattern
from swingscan.errors import ValidationFailedError
from swingscan.services import ScanService

router = APIRouter(prefix="/patterns", tags=["patterns"])


def _parse_timeframe(value: str) -> Timeframe:
    try:
        return Timeframe(value)
    except ValueError as exc:
        raise ValidationFailedError(f"invalid timeframe '{value}'") from exc


@router.get("", response_model=list[PatternDefOut], summary="List the pattern catalog")
async def list_patterns() -> list[PatternDefOut]:
    return [
        PatternDefOut(
            id=p.id,
            label=p.label,
            kind=p.kind,
            bias=p.bias,
            description=p.description,
            # Symmetrical triangle has no directional bias, so it has no
            # single breakout trigger to walk-forward backtest against.
            backtestable=p.id != "symmetrical_triangle",
        )
        for p in PATTERN_CATALOG
    ]


@router.post("/scan", response_model=PatternScanResponse, summary="Scan the universe for a pattern")
async def scan(body: PatternScanRequest) -> PatternScanResponse:
    if get_pattern(body.pattern_id) is None:
        raise ValidationFailedError(f"unknown pattern '{body.pattern_id}'")
    service = ScanService()
    matches, errors = await service.scan_pattern(
        body.pattern_id,
        provider_id=body.provider,
        timeframe=_parse_timeframe(body.timeframe),
        lookback=body.lookback,
        min_probability=body.min_probability,
        limit=body.limit,
    )
    return PatternScanResponse(
        pattern_id=body.pattern_id,
        match_count=len(matches),
        matches=[
            PatternMatchOut(
                symbol=m.symbol,
                name=m.name,
                sector=m.sector,
                pattern_id=m.pattern_id,
                bias=m.bias,
                status=m.status,
                probability=m.probability,
                last_price=m.last_price,
                neckline=m.neckline,
                target=m.target,
                entry=m.entry,
                stop=m.stop,
                description=m.description,
                detected_at=m.detected_at,
            )
            for m in matches
        ],
        errors=errors,
    )


@router.post(
    "/backtest", response_model=PatternBacktestResponse, summary="Backtest a pattern on a ticker"
)
async def backtest(body: PatternBacktestRequest) -> PatternBacktestResponse:
    pattern_def = get_pattern(body.pattern_id)
    if pattern_def is None:
        raise ValidationFailedError(f"unknown pattern '{body.pattern_id}'")
    if pattern_def.kind != "chart":
        raise ValidationFailedError(
            f"'{body.pattern_id}' is a candlestick pattern — backtest it via "
            "POST /api/v1/backtests/run with scanner_ids=["
            f"'{pattern_def.scanner_id}']"
        )
    if body.pattern_id == "symmetrical_triangle":
        raise ValidationFailedError(
            "symmetrical_triangle has no directional bias and no single breakout "
            "trigger to backtest"
        )

    service = ScanService()
    report = await service.backtest_pattern(
        body.ticker.upper(),
        body.pattern_id,
        provider_id=body.provider,
        timeframe=_parse_timeframe(body.timeframe),
        lookback=body.lookback,
        max_hold_bars=body.max_hold_bars,
        initial_equity=body.initial_equity,
        risk_per_trade_pct=body.risk_per_trade_pct,
    )
    return PatternBacktestResponse(
        symbol=report.symbol,
        pattern_id=report.pattern_id,
        metrics=report.metrics.as_dict(),
        trades=[
            PatternTradeOut(
                pattern_id=t.pattern_id,
                bias=t.bias,
                entry_ts=t.entry_ts,
                entry_price=t.entry_price,
                exit_ts=t.exit_ts,
                exit_price=t.exit_price,
                shares=t.shares,
                r_realized=t.r_realized,
                pnl=t.pnl,
                bars_held=t.bars_held,
                exit_reason=t.exit_reason,
            )
            for t in report.trades
        ],
        equity_curve=[
            {"ts": ts.isoformat(), "equity": round(float(v), 2)}
            for ts, v in zip(
                report.equity_curve.index, report.equity_curve.to_numpy(), strict=True
            )
        ],
    )


__all__ = ["router"]
