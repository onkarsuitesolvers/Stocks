"""Data-quality validators.

The OHLCV domain type guarantees structural integrity (sorted, typed, sane
OHLC). These validators produce a *report* of softer quality issues — calendar
gaps, flatlines, stale data, extreme jumps — that the ingestion layer records
per symbol without necessarily rejecting the data.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from swingscan.domain.ohlcv import OHLCVFrame


@dataclass
class QualityReport:
    ok: bool = True
    issues: list[str] = field(default_factory=list)
    metrics: dict[str, float] = field(default_factory=dict)

    def add(self, issue: str) -> None:
        self.ok = False
        self.issues.append(issue)


def check_quality(
    frame: OHLCVFrame,
    *,
    max_gap_ratio: float = 0.05,
    max_flat_run: int = 10,
    max_single_jump: float = 0.5,
) -> QualityReport:
    """Assess soft quality issues and return a report."""
    report = QualityReport()
    if frame.is_empty():
        report.add("empty frame")
        return report

    n = len(frame)
    report.metrics["bars"] = float(n)

    # Calendar gaps: relative to the median inter-bar spacing.
    deltas = frame.index.to_series().diff().dropna()
    if len(deltas) > 0:
        median = deltas.median()
        big_gaps = int((deltas > median * 3).sum())
        report.metrics["gap_ratio"] = big_gaps / n
        if big_gaps / n > max_gap_ratio:
            report.add(f"excessive calendar gaps: {big_gaps} ({big_gaps / n:.1%})")

    # Flatlines: long runs of identical close (often a data feed error).
    close = frame.close.to_numpy()
    flat = _max_run(np.diff(close) == 0)
    report.metrics["max_flat_run"] = float(flat)
    if flat >= max_flat_run:
        report.add(f"flatline run of {flat} bars")

    # Extreme single-bar jumps that likely indicate an unadjusted split.
    returns = np.abs(np.diff(close) / close[:-1])
    if returns.size:
        worst = float(np.max(returns))
        report.metrics["max_abs_return"] = worst
        if worst > max_single_jump:
            report.add(f"extreme single-bar move: {worst:.1%} (possible unadjusted split)")

    # Staleness handled by the caller (needs 'now'); we expose the last ts metric.
    report.metrics["last_ts_epoch"] = float(frame.index[-1].timestamp())
    return report


def _max_run(mask: np.ndarray) -> int:
    """Length of the longest run of True values."""
    best = run = 0
    for value in mask:
        run = run + 1 if value else 0
        best = max(best, run)
    return best


__all__ = ["QualityReport", "check_quality"]
