"""Horizontal support/resistance level clustering.

Swing highs and lows tend to recur at the same prices. This module clusters
nearby swing prices into horizontal levels, scoring each by the number of
touches and their recency. Bandwidth defaults to a fraction of ATR so the
clustering scales with the instrument's volatility.
"""

from __future__ import annotations

from dataclasses import dataclass

from swingscan.ta.swings import SwingPoint


@dataclass(frozen=True)
class HorizontalLevel:
    price: float
    touches: int
    first_index: int
    last_index: int
    strength: float  # 0..1


def cluster_levels(
    swings: list[SwingPoint],
    tolerance: float,
    *,
    total_bars: int | None = None,
) -> list[HorizontalLevel]:
    """Cluster swing points into horizontal levels.

    ``tolerance`` is the absolute price bandwidth within which swings are
    considered the same level (typically ``0.5 * ATR``). Levels are returned
    sorted by descending strength. Strength combines touch count and recency.
    """
    if not swings or tolerance <= 0:
        return []

    ordered = sorted(swings, key=lambda s: s.price)
    max_index = total_bars or max(s.index for s in swings) + 1

    clusters: list[list[SwingPoint]] = []
    current: list[SwingPoint] = [ordered[0]]
    for point in ordered[1:]:
        if point.price - current[-1].price <= tolerance:
            current.append(point)
        else:
            clusters.append(current)
            current = [point]
    clusters.append(current)

    levels: list[HorizontalLevel] = []
    max_touches = max(len(c) for c in clusters)
    for cluster in clusters:
        touches = len(cluster)
        price = sum(p.price for p in cluster) / touches
        first_index = min(p.index for p in cluster)
        last_index = max(p.index for p in cluster)
        recency = last_index / max_index if max_index else 0.0
        touch_score = touches / max_touches
        strength = round(0.6 * touch_score + 0.4 * recency, 4)
        levels.append(
            HorizontalLevel(
                price=round(price, 6),
                touches=touches,
                first_index=first_index,
                last_index=last_index,
                strength=strength,
            )
        )

    levels.sort(key=lambda level: level.strength, reverse=True)
    return levels


def nearest_level(
    levels: list[HorizontalLevel], price: float, *, above: bool
) -> HorizontalLevel | None:
    """Return the nearest level strictly above (resistance) or below (support)."""
    candidates = [
        level for level in levels if (level.price > price) == above and level.price != price
    ]
    if not candidates:
        return None
    return min(candidates, key=lambda level: abs(level.price - price))


__all__ = ["HorizontalLevel", "cluster_levels", "nearest_level"]
