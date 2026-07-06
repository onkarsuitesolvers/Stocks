"""ORM models.

A compact core of the full schema: scan runs and signals. Nested signal
structures (levels, scores, patterns, indicator snapshot) are stored as JSON so
the signal record is self-contained and reproducible without a sprawl of child
tables at this stage. The full relational expansion in
``docs/02-database-schema.md`` is layered on as later phases need querying.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from swingscan.db.base import Base


class ScanRunRow(Base):
    __tablename__ = "scan_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="succeeded")
    timeframe: Mapped[str] = mapped_column(String(8))
    universe_size: Mapped[int] = mapped_column(Integer, default=0)
    signals_count: Mapped[int] = mapped_column(Integer, default=0)
    git_sha: Mapped[str] = mapped_column(String(64), default="unknown")

    signals: Mapped[list[SignalRow]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class SignalRow(Base):
    __tablename__ = "signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("scan_runs.id", ondelete="CASCADE"), index=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    scanner_id: Mapped[str] = mapped_column(String(48), index=True)
    scanner_version: Mapped[str] = mapped_column(String(16), default="0.1.0")
    category: Mapped[str] = mapped_column(String(16))
    bias: Mapped[str] = mapped_column(String(8))
    timeframe: Mapped[str] = mapped_column(String(8))
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    confidence: Mapped[float] = mapped_column(Float)
    ml_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    composite_score: Mapped[int] = mapped_column(Integer, index=True)
    narrative_short: Mapped[str] = mapped_column(String, default="")
    narrative_long: Mapped[str] = mapped_column(String, default="")
    expected_holding_days: Mapped[int | None] = mapped_column(Integer, nullable=True)

    patterns: Mapped[list[Any]] = mapped_column(JSON, default=list)
    levels: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    scores: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    indicator_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    extra: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    run: Mapped[ScanRunRow] = relationship(back_populates="signals")


__all__ = ["ScanRunRow", "SignalRow"]
