"""Fibonacci retracement and extension levels."""

from __future__ import annotations

from dataclasses import dataclass

RETRACEMENTS: tuple[float, ...] = (0.236, 0.382, 0.5, 0.618, 0.786)
EXTENSIONS: tuple[float, ...] = (1.272, 1.618, 2.0, 2.618, 3.618)


@dataclass(frozen=True)
class FibLevel:
    ratio: float
    price: float
    kind: str  # "retracement" | "extension"


def fib_levels(
    swing_low: float,
    swing_high: float,
    *,
    uptrend: bool = True,
) -> list[FibLevel]:
    """Compute retracement and extension levels for a swing.

    For an uptrend (measuring a low→high leg), retracements are measured down
    from the high and extensions project above it. For a downtrend the geometry
    is mirrored. Raises if the swing is degenerate.
    """
    span = swing_high - swing_low
    if span <= 0:
        raise ValueError("swing_high must be greater than swing_low")

    levels: list[FibLevel] = []
    if uptrend:
        for r in RETRACEMENTS:
            levels.append(FibLevel(r, round(swing_high - span * r, 6), "retracement"))
        for r in EXTENSIONS:
            levels.append(FibLevel(r, round(swing_low + span * r, 6), "extension"))
    else:
        for r in RETRACEMENTS:
            levels.append(FibLevel(r, round(swing_low + span * r, 6), "retracement"))
        for r in EXTENSIONS:
            levels.append(FibLevel(r, round(swing_high - span * r, 6), "extension"))
    return levels


__all__ = ["EXTENSIONS", "FibLevel", "RETRACEMENTS", "fib_levels"]
