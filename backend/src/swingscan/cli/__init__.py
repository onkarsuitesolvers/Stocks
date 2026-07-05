"""Operational command-line interface.

Invoked as ``swingscan <command>`` (installed console script) or
``python -m swingscan``. Phase 0 ships ``version``, ``config``, and ``serve``;
later phases add ``ingest``, ``scan``, ``backtest``, ``ml``, ``migrate``, and
``seed`` subcommands.
"""

from __future__ import annotations

from swingscan.cli.main import app

__all__ = ["app"]
