"""Alert filter DSL evaluator.

A filter is a plain dict of conditions; a signal matches when it satisfies every
condition present. Unknown keys are ignored so the DSL can grow without breaking
stored rules. Supported keys:

- ``bias``: "long" | "short"
- ``min_composite_score`` / ``max_composite_score``: int
- ``min_confidence``: float
- ``scanner_id_in`` / ``scanner_id_not_in``: list[str]
- ``categories_in``: list[str]
- ``patterns_in``: list[str] (matches if any pattern id is in the list)
- ``timeframe``: str
- ``symbols_in`` / ``symbols_not_in``: list[str]
"""

from __future__ import annotations

from typing import Any

from swingscan.domain.signals import Signal


def evaluate_filter(flt: dict[str, Any], signal: Signal) -> bool:
    """Return True if ``signal`` satisfies every condition in ``flt``."""
    if "bias" in flt and signal.bias.value != flt["bias"]:
        return False
    if "timeframe" in flt and signal.timeframe.value != flt["timeframe"]:
        return False

    score = signal.composite_score
    if "min_composite_score" in flt and score < flt["min_composite_score"]:
        return False
    if "max_composite_score" in flt and score > flt["max_composite_score"]:
        return False
    if "min_confidence" in flt and signal.confidence < flt["min_confidence"]:
        return False

    if "scanner_id_in" in flt and signal.scanner_id not in flt["scanner_id_in"]:
        return False
    if "scanner_id_not_in" in flt and signal.scanner_id in flt["scanner_id_not_in"]:
        return False

    if "categories_in" in flt and signal.category.value not in flt["categories_in"]:
        return False

    if "patterns_in" in flt:
        wanted = set(flt["patterns_in"])
        if not wanted.intersection(signal.pattern_ids):
            return False

    symbol = signal.symbol.upper()
    if "symbols_in" in flt and symbol not in {s.upper() for s in flt["symbols_in"]}:
        return False
    return not ("symbols_not_in" in flt and symbol in {s.upper() for s in flt["symbols_not_in"]})


__all__ = ["evaluate_filter"]
