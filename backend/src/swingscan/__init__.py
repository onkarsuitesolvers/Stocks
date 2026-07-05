"""SwingScan — AI Swing Trading Scanner & Pattern Recognition Platform.

The importable package root. Submodules are organized by responsibility:

- ``config``       — application settings (Pydantic ``Settings``)
- ``logging``      — structured logging configuration
- ``errors``       — the canonical application error taxonomy
- ``constants``    — shared enums and constants
- ``api``          — the HTTP/WebSocket layer (no business logic)
- ``cli``          — operational command-line entrypoints

Later phases add ``providers``, ``ingestion``, ``indicators``, ``ta``,
``scanners``, ``engine``, ``risk``, ``ml``, ``backtest``, ``alerts``, ``auth``,
``db``, ``workers``, and ``scheduler``.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
