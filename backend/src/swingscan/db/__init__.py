"""Persistence layer.

Async SQLAlchemy 2.0 over SQLite (dev/test) or PostgreSQL (production). Models
mirror the schema in ``docs/02-database-schema.md``; nested signal structures are
stored as JSON columns for compactness. Repositories are the only place SQL is
written.
"""

from __future__ import annotations

from swingscan.db.base import Database
from swingscan.db.repositories.signals import SignalRepository

__all__ = ["Database", "SignalRepository"]
