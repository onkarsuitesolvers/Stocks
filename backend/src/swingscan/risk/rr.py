"""Reward-to-risk calculations for a signal's target ladder."""

from __future__ import annotations

from swingscan.domain.signals import Signal


def reward_risk_ratios(signal: Signal) -> dict[int, float]:
    """Return the R:R for each target sequence on the signal."""
    risk = signal.levels.risk_per_share()
    if risk <= 0:
        return {}
    entry = signal.levels.entry.price
    return {t.seq: round(abs(t.price - entry) / risk, 3) for t in signal.levels.targets}


def blended_expectancy(signal: Signal, hit_probabilities: dict[int, float]) -> float:
    """Expected R given per-target hit probabilities and a full-stop otherwise.

    ``hit_probabilities`` maps a target seq to the probability price reaches at
    least that target. The residual probability is assumed to stop out at -1R.
    """
    rrs = reward_risk_ratios(signal)
    if not rrs:
        return 0.0
    # Marginal probability of exiting exactly at each target.
    seqs = sorted(rrs)
    expectancy = 0.0
    prev_p = 0.0
    cumulative = 0.0
    for seq in seqs:
        p = hit_probabilities.get(seq, 0.0)
        marginal = max(0.0, p - prev_p)
        expectancy += marginal * rrs[seq]
        cumulative += marginal
        prev_p = p
    stop_prob = max(0.0, 1.0 - cumulative)
    expectancy += stop_prob * -1.0
    return round(expectancy, 3)


__all__ = ["blended_expectancy", "reward_risk_ratios"]
