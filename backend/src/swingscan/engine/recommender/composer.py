"""Tier-1 deterministic narrative composer.

Renders a short and a long natural-language rationale straight from the
structured :class:`Signal`. Every number in the text comes from the signal's own
fields, so the narrative can never disagree with the data. This is the default
recommendation path — no external LLM required.
"""

from __future__ import annotations

from swingscan.constants import Bias
from swingscan.domain.signals import Signal
from swingscan.engine.context import ScanContext

_DIRECTION = {Bias.LONG: "long", Bias.SHORT: "short"}


def compose_narrative(ctx: ScanContext, signal: Signal) -> tuple[str, str]:
    """Return ``(narrative_short, narrative_long)`` for a scored signal."""
    bias = _DIRECTION[signal.bias]
    patterns = ", ".join(p.pattern_id.replace("_", " ") for p in signal.patterns) or "signal"
    entry = signal.levels.entry.price
    stop = signal.levels.stop.price
    t1 = signal.levels.targets[0] if signal.levels.targets else None
    rr = signal.levels.rr_to(1)

    short = (
        f"{signal.symbol}: {patterns} — {bias} setup. "
        f"Entry {entry:.2f}, stop {stop:.2f}"
        + (f", first target {t1.price:.2f} (R:R {rr:.1f})." if t1 else ".")
    )

    parts: list[str] = []
    parts.append(
        f"{signal.symbol} qualifies as a {bias} swing candidate on the "
        f"{signal.timeframe.value} timeframe via the {signal.scanner_id} scanner."
    )
    if signal.patterns:
        parts.append(f"Detected pattern(s): {patterns}.")
    parts.append(signal.levels.entry.rationale or f"Entry near {entry:.2f}.")
    stop_reason = signal.levels.stop.rationale or "structure-based"
    parts.append(f"Risk is defined by a stop at {stop:.2f} ({stop_reason}).")
    if signal.levels.targets:
        target_text = ", ".join(
            f"T{t.seq} {t.price:.2f}" + (f" (R:R {t.rr:.1f})" if t.rr else "")
            for t in signal.levels.targets
        )
        parts.append(f"Targets: {target_text}.")

    snap = signal.indicator_snapshot
    context_bits: list[str] = []
    if "rsi" in snap:
        context_bits.append(f"RSI {snap['rsi']:.0f}")
    if "adx" in snap:
        context_bits.append(f"ADX {snap['adx']:.0f}")
    if "atr_pct" in snap:
        context_bits.append(f"ATR {snap['atr_pct']:.1f}% of price")
    if context_bits:
        parts.append("Context: " + ", ".join(context_bits) + ".")

    if signal.score is not None:
        parts.append(
            f"Composite score {signal.score.overall}/100 "
            f"(trend {signal.score.trend}, momentum {signal.score.momentum}, "
            f"pattern {signal.score.pattern}, volume {signal.score.volume})."
        )
    if signal.expected_holding_days:
        parts.append(f"Expected holding period around {signal.expected_holding_days} bars.")

    return short, " ".join(parts)


__all__ = ["compose_narrative"]
