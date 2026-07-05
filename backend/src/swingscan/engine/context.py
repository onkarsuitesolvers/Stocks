"""ScanContext — everything a scanner needs for one symbol on one timeframe.

The context carries the OHLCV frame and the precomputed IndicatorBundle, plus
lazily-computed structural analysis (swing points, zigzag pivots, horizontal
levels) cached so multiple scanners share the work. Scanners read from the
context and never fetch, recompute indicators, or perform I/O.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property

import pandas as pd

from swingscan.constants import Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.indicators.bundle import IndicatorBundle
from swingscan.ta.levels import HorizontalLevel, cluster_levels
from swingscan.ta.swings import SwingPoint, swing_points
from swingscan.ta.zigzag import Pivot, zigzag


@dataclass
class ScanContext:
    """Immutable-by-convention input to every scanner."""

    symbol: str
    frame: OHLCVFrame
    timeframe: Timeframe
    bundle: IndicatorBundle
    params: dict[str, object] = field(default_factory=dict)
    swing_k: int = 3
    zigzag_pct: float = 0.03

    @classmethod
    def build(
        cls,
        symbol: str,
        frame: OHLCVFrame,
        timeframe: Timeframe,
        *,
        swing_k: int = 3,
        zigzag_pct: float = 0.03,
    ) -> ScanContext:
        """Build a context, computing the indicator bundle once."""
        return cls(
            symbol=symbol,
            frame=frame,
            timeframe=timeframe,
            bundle=IndicatorBundle.build(frame),
            swing_k=swing_k,
            zigzag_pct=zigzag_pct,
        )

    # -- convenience accessors ---------------------------------------------

    @property
    def last_ts(self) -> pd.Timestamp:
        return self.frame.index[-1]

    @property
    def last_close(self) -> float:
        return float(self.frame.close.iloc[-1])

    @property
    def last_atr(self) -> float:
        value = self.bundle.atr.iloc[-1]
        return float(value) if pd.notna(value) else 0.0

    def avg_volume(self, lookback: int = 20) -> float:
        vol = self.frame.volume.tail(lookback)
        return float(vol.mean()) if len(vol) else 0.0

    # -- cached structural analysis ----------------------------------------

    @cached_property
    def swings(self) -> list[SwingPoint]:
        return swing_points(self.frame.high, self.frame.low, self.swing_k)

    @cached_property
    def pivots(self) -> list[Pivot]:
        return zigzag(self.frame.high, self.frame.low, self.zigzag_pct)

    @cached_property
    def levels(self) -> list[HorizontalLevel]:
        tol = max(self.last_atr * 0.5, self.last_close * 0.002)
        return cluster_levels(self.swings, tolerance=tol, total_bars=len(self.frame))

    def has_history(self, minimum: int) -> bool:
        return len(self.frame) >= minimum


__all__ = ["ScanContext"]
