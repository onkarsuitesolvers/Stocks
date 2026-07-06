"""Signal + scan-run persistence."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from swingscan.db.models import ScanRunRow, SignalRow
from swingscan.domain.signals import Signal
from swingscan.engine.runner import ScanResult


class SignalRepository:
    """Persist scan results and query stored signals."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save_run(self, result: ScanResult, *, git_sha: str = "unknown") -> int:
        """Persist a scan result as a run + its signals; return the run id."""
        run = ScanRunRow(
            status="succeeded",
            timeframe=result.timeframe.value,
            universe_size=1,
            signals_count=len(result.signals),
            git_sha=git_sha,
        )
        run.signals = [_to_row(sig) for sig in result.signals]
        self._session.add(run)
        await self._session.flush()
        return run.id

    async def recent_signals(
        self, *, symbol: str | None = None, min_score: int = 0, limit: int = 50
    ) -> list[SignalRow]:
        """Return recent stored signals, optionally filtered by symbol and score."""
        stmt = select(SignalRow).where(SignalRow.composite_score >= min_score)
        if symbol is not None:
            stmt = stmt.where(SignalRow.symbol == symbol.upper())
        stmt = stmt.order_by(SignalRow.composite_score.desc(), SignalRow.detected_at.desc()).limit(
            limit
        )
        rows = await self._session.execute(stmt)
        return list(rows.scalars().all())


def _to_row(sig: Signal) -> SignalRow:
    return SignalRow(
        symbol=sig.symbol,
        scanner_id=sig.scanner_id,
        scanner_version=sig.scanner_version,
        category=sig.category.value,
        bias=sig.bias.value,
        timeframe=sig.timeframe.value,
        detected_at=sig.detected_at.to_pydatetime(),
        confidence=sig.confidence,
        ml_confidence=sig.ml_confidence,
        composite_score=sig.composite_score,
        narrative_short=sig.narrative_short,
        narrative_long=sig.narrative_long,
        expected_holding_days=sig.expected_holding_days,
        patterns=[{"pattern_id": p.pattern_id, "strength": p.strength} for p in sig.patterns],
        levels={
            "entry": {"price": sig.levels.entry.price, "rationale": sig.levels.entry.rationale},
            "stop": {"price": sig.levels.stop.price, "rationale": sig.levels.stop.rationale},
            "targets": [{"seq": t.seq, "price": t.price, "rr": t.rr} for t in sig.levels.targets],
        },
        scores=sig.score.as_dict() if sig.score else None,
        indicator_snapshot=sig.indicator_snapshot,
        extra=_json_safe(sig.extra),
    )


def _json_safe(data: dict[str, object]) -> dict[str, object]:
    """Coerce values to JSON-serializable forms (lists, numbers, strings)."""
    out: dict[str, object] = {}
    for key, value in data.items():
        if isinstance(value, str | int | float | bool) or value is None:
            out[key] = value
        elif isinstance(value, list | tuple):
            out[key] = list(value)
        else:
            out[key] = str(value)
    return out


__all__ = ["SignalRepository"]
