"""Confluence — combine multiple signals on the same symbol/day.

When several scanners fire on the same symbol with the same bias, the setup is
stronger than any one signal. This module picks the best signal and applies a
bounded confluence bonus to its composite score, recording the corroborating
scanners.
"""

from __future__ import annotations

from collections import defaultdict

from swingscan.constants import Bias
from swingscan.domain.signals import Signal

CONFLUENCE_BONUS_PER_EXTRA = 4  # points added per corroborating signal
MAX_CONFLUENCE_BONUS = 12


def apply_confluence(signals: list[Signal]) -> list[Signal]:
    """Group by (symbol, bias), boost the strongest, and annotate corroboration.

    Returns one representative signal per (symbol, bias) group — the highest
    composite score — with its score boosted by the confluence of the others and
    the corroborating scanner ids recorded in ``extra['confluence']``.
    """
    groups: dict[tuple[str, Bias], list[Signal]] = defaultdict(list)
    for sig in signals:
        groups[(sig.symbol, sig.bias)].append(sig)

    result: list[Signal] = []
    for members in groups.values():
        best = max(members, key=lambda s: s.composite_score)
        extras = len(members) - 1
        if extras > 0 and best.score is not None:
            bonus = min(MAX_CONFLUENCE_BONUS, extras * CONFLUENCE_BONUS_PER_EXTRA)
            boosted = min(100, best.score.overall + bonus)
            best.score = _with_overall(best.score, boosted)
            best.extra = {
                **best.extra,
                "confluence": [s.scanner_id for s in members if s is not best],
                "confluence_bonus": bonus,
            }
        result.append(best)

    result.sort(key=lambda s: s.composite_score, reverse=True)
    return result


def _with_overall(score, overall: int):  # type: ignore[no-untyped-def]
    from swingscan.domain.signals import SignalScore

    return SignalScore(
        trend=score.trend,
        momentum=score.momentum,
        pattern=score.pattern,
        volume=score.volume,
        breakout=score.breakout,
        risk=score.risk,
        reward=score.reward,
        overall=overall,
    )


__all__ = ["apply_confluence"]
