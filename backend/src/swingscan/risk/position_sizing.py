"""Position sizing based on fixed-fractional risk."""

from __future__ import annotations

from dataclasses import dataclass

from swingscan.constants import Bias
from swingscan.domain.signals import Signal


@dataclass(frozen=True)
class PositionPlan:
    shares: int
    entry: float
    stop: float
    risk_per_share: float
    cash_at_risk: float
    position_value: float
    risk_pct_of_equity: float
    rr_target1: float
    max_loss: float

    def as_dict(self) -> dict[str, float | int]:
        return {
            "shares": self.shares,
            "entry": round(self.entry, 4),
            "stop": round(self.stop, 4),
            "risk_per_share": round(self.risk_per_share, 4),
            "cash_at_risk": round(self.cash_at_risk, 2),
            "position_value": round(self.position_value, 2),
            "risk_pct_of_equity": round(self.risk_pct_of_equity, 4),
            "rr_target1": round(self.rr_target1, 3),
            "max_loss": round(self.max_loss, 2),
        }


def size_position(
    signal: Signal,
    *,
    account_equity: float,
    risk_per_trade_pct: float = 1.0,
    max_position_pct: float = 25.0,
    allow_fractional: bool = False,
) -> PositionPlan:
    """Compute a position plan sized so the stop-out loss ≈ risk budget.

    - ``risk_per_trade_pct`` is the fraction of equity risked if the stop hits.
    - Share count is capped so the position value never exceeds
      ``max_position_pct`` of equity (concentration guard).
    """
    if account_equity <= 0:
        raise ValueError("account_equity must be positive")
    if not 0 < risk_per_trade_pct <= 100:
        raise ValueError("risk_per_trade_pct must be in (0, 100]")

    entry = signal.levels.entry.price
    stop = signal.levels.stop.price
    risk_per_share = abs(entry - stop)
    if risk_per_share <= 0:
        raise ValueError("entry and stop must differ")

    budget = account_equity * (risk_per_trade_pct / 100.0)
    raw_shares = budget / risk_per_share

    # Concentration cap on position value.
    max_value = account_equity * (max_position_pct / 100.0)
    if entry > 0:
        raw_shares = min(raw_shares, max_value / entry)

    shares = raw_shares if allow_fractional else float(int(raw_shares))
    shares = max(shares, 0.0)

    cash_at_risk = shares * risk_per_share
    position_value = shares * entry
    return PositionPlan(
        shares=int(shares) if not allow_fractional else shares,  # type: ignore[arg-type]
        entry=entry,
        stop=stop,
        risk_per_share=risk_per_share,
        cash_at_risk=cash_at_risk,
        position_value=position_value,
        risk_pct_of_equity=cash_at_risk / account_equity * 100.0,
        rr_target1=signal.levels.rr_to(1),
        max_loss=cash_at_risk if signal.bias is Bias.LONG else cash_at_risk,
    )


__all__ = ["PositionPlan", "size_position"]
