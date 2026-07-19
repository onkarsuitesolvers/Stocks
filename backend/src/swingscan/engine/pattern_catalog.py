"""Pattern catalog — the canonical list of patterns the scanner page browses.

Two families:

* **structural chart patterns** (:mod:`swingscan.ta.chart_patterns`) — geometric
  shapes (double tops, head & shoulders, triangles/wedges) detected from
  zigzag pivots. They have no registered scanner behind them, so probability
  scoring and backtesting for these are handled by
  :mod:`swingscan.engine.pattern_scan` and :mod:`swingscan.backtest.pattern_backtest`.
* **candlestick patterns** — already backed by a registered scanner
  (:mod:`swingscan.scanners.candlestick`) with its own confidence scoring and
  a real entry/stop/target. For these we defer to the existing scanner engine
  and the general-purpose backtest endpoint.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PatternDef:
    id: str
    label: str
    kind: str  # "chart" | "candlestick"
    bias: str  # "bullish" | "bearish" | "neutral"
    description: str
    scanner_id: str | None = None  # set only for scanner-backed (candlestick) patterns


PATTERN_CATALOG: tuple[PatternDef, ...] = (
    PatternDef(
        id="double_top",
        label="Double Top",
        kind="chart",
        bias="bearish",
        description=(
            "Two peaks near the same level with a pullback between them — "
            "bearish reversal once the neckline breaks."
        ),
    ),
    PatternDef(
        id="double_bottom",
        label="Double Bottom",
        kind="chart",
        bias="bullish",
        description=(
            "Two troughs near the same level with a bounce between them — "
            "bullish reversal once the neckline breaks."
        ),
    ),
    PatternDef(
        id="head_and_shoulders",
        label="Head & Shoulders",
        kind="chart",
        bias="bearish",
        description=(
            "A taller middle peak flanked by two similar shoulders — bearish "
            "reversal once the neckline breaks."
        ),
    ),
    PatternDef(
        id="inverse_head_and_shoulders",
        label="Inverse Head & Shoulders",
        kind="chart",
        bias="bullish",
        description=(
            "A deeper middle trough flanked by two similar shoulders — bullish "
            "reversal once the neckline breaks."
        ),
    ),
    PatternDef(
        id="ascending_triangle",
        label="Ascending Triangle",
        kind="chart",
        bias="bullish",
        description=(
            "Flat resistance with rising support — bullish continuation as the range narrows."
        ),
    ),
    PatternDef(
        id="descending_triangle",
        label="Descending Triangle",
        kind="chart",
        bias="bearish",
        description=(
            "Flat support with falling resistance — bearish continuation as the range narrows."
        ),
    ),
    PatternDef(
        id="symmetrical_triangle",
        label="Symmetrical Triangle",
        kind="chart",
        bias="neutral",
        description=(
            "Converging trendlines with no clear slope bias — the breakout "
            "direction confirms the trade."
        ),
    ),
    PatternDef(
        id="rising_wedge",
        label="Rising Wedge",
        kind="chart",
        bias="bearish",
        description="Both trendlines rise but converge — typically resolves bearish.",
    ),
    PatternDef(
        id="falling_wedge",
        label="Falling Wedge",
        kind="chart",
        bias="bullish",
        description="Both trendlines fall but converge — typically resolves bullish.",
    ),
    PatternDef(
        id="hammer",
        label="Hammer",
        kind="candlestick",
        bias="bullish",
        description=(
            "Long lower wick, small body, at the low of a downtrend — bullish reversal candle."
        ),
        scanner_id="hammer",
    ),
    PatternDef(
        id="shooting_star",
        label="Shooting Star",
        kind="candlestick",
        bias="bearish",
        description=(
            "Long upper wick, small body, at the high of an uptrend — bearish reversal candle."
        ),
        scanner_id="shooting_star",
    ),
    PatternDef(
        id="bullish_engulfing",
        label="Bullish Engulfing",
        kind="candlestick",
        bias="bullish",
        description="A bullish candle fully engulfing the prior bearish candle after a down leg.",
        scanner_id="bullish_engulfing",
    ),
    PatternDef(
        id="bearish_engulfing",
        label="Bearish Engulfing",
        kind="candlestick",
        bias="bearish",
        description="A bearish candle fully engulfing the prior bullish candle after an up leg.",
        scanner_id="bearish_engulfing",
    ),
)

_BY_ID: dict[str, PatternDef] = {p.id: p for p in PATTERN_CATALOG}


def get_pattern(pattern_id: str) -> PatternDef | None:
    return _BY_ID.get(pattern_id)


__all__ = ["PATTERN_CATALOG", "PatternDef", "get_pattern"]
