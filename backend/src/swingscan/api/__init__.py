"""HTTP and WebSocket layer.

This package contains only transport concerns: routing, request/response
schemas, middleware, authentication wiring, and serialization. It holds no
business logic — every calculation lives in ``engine``, ``indicators``, ``ta``,
``scanners``, ``risk``, ``ml``, or ``backtest`` and is reached through service
functions and repositories.
"""

from __future__ import annotations
