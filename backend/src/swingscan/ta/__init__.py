"""Technical-analysis primitives shared by scanners.

Swing extraction, zigzag pivots, horizontal level clustering, trendline fitting,
and Fibonacci levels. These operate on OHLCV frames or Series and produce the
structural inputs (pivots, levels, lines) that pattern scanners match against.
"""

from __future__ import annotations

from swingscan.ta.fibonacci import fib_levels
from swingscan.ta.levels import HorizontalLevel, cluster_levels
from swingscan.ta.swings import SwingPoint, swing_points
from swingscan.ta.trendlines import Trendline, fit_trendline
from swingscan.ta.zigzag import Pivot, zigzag

__all__ = [
    "HorizontalLevel",
    "Pivot",
    "SwingPoint",
    "Trendline",
    "cluster_levels",
    "fib_levels",
    "fit_trendline",
    "swing_points",
    "zigzag",
]
