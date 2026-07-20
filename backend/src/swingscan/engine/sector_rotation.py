"""Sector rotation ranking.

Ranks sectors (and the stocks within them) by recent price momentum, as a
proxy for "money is rotating in here and likely keeps rotating in over the
next 1-2 weeks" — not a forecast, a relative-strength heuristic. A stock only
qualifies for a sector's "top picks" list if it is both showing strong
trailing momentum *and* trading above its own 20-day EMA (i.e. already in a
short-term uptrend), on the premise that established rotation is more likely
to persist a little longer than to reverse immediately.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from swingscan.engine.context import ScanContext


@dataclass(frozen=True)
class SymbolMomentum:
    symbol: str
    name: str
    sector: str
    momentum_pct: float
    last_price: float
    above_ema20: bool
    score: int


@dataclass(frozen=True)
class SectorRanking:
    sector: str
    avg_momentum_pct: float
    top_stocks: tuple[SymbolMomentum, ...]


def symbol_momentum(
    ctx: ScanContext, *, symbol: str, name: str, sector: str, trading_days: int
) -> SymbolMomentum:
    """Trailing rate-of-change over ``trading_days`` bars, plus a trend filter."""
    closes = ctx.frame.close
    window = min(trading_days, len(closes) - 1)
    if window < 1:
        momentum_pct = 0.0
    else:
        past = float(closes.iloc[-window - 1])
        momentum_pct = (ctx.last_close - past) / past * 100.0 if past > 0 else 0.0

    ema20 = ctx.bundle.ema.get(20)
    above_ema20 = False
    if ema20 is not None:
        v = float(ema20.iloc[-1])
        if not math.isnan(v):
            above_ema20 = ctx.last_close > v

    adx = float(ctx.bundle.adx.iloc[-1])
    trend_bonus = 8.0 if (not math.isnan(adx) and 15.0 <= adx <= 45.0) else 0.0

    score = 50.0 + max(-35.0, min(35.0, momentum_pct * 3.0))
    score += 10.0 if above_ema20 else -10.0
    score += trend_bonus

    return SymbolMomentum(
        symbol=symbol,
        name=name,
        sector=sector,
        momentum_pct=round(momentum_pct, 2),
        last_price=round(ctx.last_close, 4),
        above_ema20=above_ema20,
        score=max(0, min(99, round(score))),
    )


def rank_sectors(
    momentums: list[SymbolMomentum], *, top_sectors: int, top_stocks_per_sector: int
) -> list[SectorRanking]:
    """Group by sector, rank sectors by average momentum, and keep the best
    trending stocks (above their own 20-EMA) within each of the top sectors.
    """
    by_sector: dict[str, list[SymbolMomentum]] = {}
    for m in momentums:
        by_sector.setdefault(m.sector, []).append(m)

    rankings: list[SectorRanking] = []
    for sector, stocks in by_sector.items():
        avg = sum(s.momentum_pct for s in stocks) / len(stocks)
        qualifying = sorted(
            (s for s in stocks if s.above_ema20),
            key=lambda s: s.score,
            reverse=True,
        )
        top = tuple(qualifying[:top_stocks_per_sector])
        rankings.append(
            SectorRanking(sector=sector, avg_momentum_pct=round(avg, 2), top_stocks=top)
        )

    rankings.sort(key=lambda r: r.avg_momentum_pct, reverse=True)
    return rankings[:top_sectors]


__all__ = ["SectorRanking", "SymbolMomentum", "rank_sectors", "symbol_momentum"]
