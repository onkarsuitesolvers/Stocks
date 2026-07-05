"""Transaction cost model: commission and slippage."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CostModel:
    """Commission and slippage in basis points of notional.

    ``commission_bps`` is charged per side; ``slippage_bps`` models adverse fill
    on both entry and exit (price moves against you by this fraction).
    """

    commission_bps: float = 3.0
    slippage_bps: float = 5.0

    def entry_price(self, price: float, *, is_long: bool) -> float:
        """Adjust an entry fill for slippage (you pay up when buying)."""
        slip = price * self.slippage_bps / 10_000.0
        return price + slip if is_long else price - slip

    def exit_price(self, price: float, *, is_long: bool) -> float:
        """Adjust an exit fill for slippage (you sell lower)."""
        slip = price * self.slippage_bps / 10_000.0
        return price - slip if is_long else price + slip

    def commission(self, notional: float) -> float:
        """Commission for one side on a notional value."""
        return abs(notional) * self.commission_bps / 10_000.0


__all__ = ["CostModel"]
