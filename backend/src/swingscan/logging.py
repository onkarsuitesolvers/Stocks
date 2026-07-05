"""Structured logging configuration.

We use :mod:`structlog` for our own loggers (rendered directly via a
``PrintLoggerFactory`` for speed) and bridge the stdlib logging module
(uvicorn, sqlalchemy, …) through a :class:`structlog.stdlib.ProcessorFormatter`
so every line — ours or a third party's — comes out in the same format.

Key design points:

- ``add_logger_name`` is stdlib-specific (it reads ``logger.name``) so it lives
  *only* in the stdlib bridge's pre-chain, never in the native structlog chain.
- Native loggers carry their name via an explicit ``logger`` bound value set in
  :func:`get_logger`, so the ``logger`` field is present on every line.
- Contextvars (request_id, run_id, symbol, …) are merged in automatically.

Call :func:`configure_logging` exactly once at process startup.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog

# The shared context variables that any part of the app may bind. Using
# structlog's contextvars integration means these survive across ``await`` points
# within the same asyncio task.
bind_contextvars = structlog.contextvars.bind_contextvars
clear_contextvars = structlog.contextvars.clear_contextvars
unbind_contextvars = structlog.contextvars.unbind_contextvars


def configure_logging(settings: object) -> None:
    """Configure structlog + stdlib logging for the whole process.

    ``settings`` is duck-typed (``log_level``, ``log_format``, ``git_sha``) to
    avoid a hard import cycle with :mod:`swingscan.config`.
    """
    level_name = str(getattr(settings, "log_level", "INFO"))
    log_format = str(getattr(settings, "log_format", "json"))
    git_sha = str(getattr(settings, "git_sha", "unknown"))
    level = getattr(logging, level_name, logging.INFO)

    # Processors shared by native structlog and the stdlib bridge. Native loggers
    # carry their name under ``logger_name`` (a lazy initial value); normalize it
    # to ``logger`` so both native and stdlib lines use the same key.
    base_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        _normalize_logger_key,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        _add_git_sha(git_sha),
    ]

    if log_format == "json":
        renderer: structlog.types.Processor = structlog.processors.JSONRenderer(
            serializer=_orjson_dumps
        )
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=sys.stderr.isatty())

    structlog.configure(
        processors=[*base_processors, structlog.processors.format_exc_info, renderer],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
        cache_logger_on_first_use=True,
    )

    # Bridge stdlib logging through the same renderer. ``add_logger_name`` is safe
    # here because the foreign pre-chain runs against real stdlib loggers.
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            foreign_pre_chain=[*base_processors, structlog.stdlib.add_logger_name],
            processors=[
                structlog.stdlib.ProcessorFormatter.remove_processors_meta,
                renderer,
            ],
        )
    )
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)

    # Tame noisy libraries.
    logging.getLogger("uvicorn.access").setLevel(max(level, logging.WARNING))


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Return a lazy structlog logger tagged with ``name`` under the ``logger`` key.

    The logger is left as a lazy proxy (never eagerly ``.bind()``-ed) so that
    module-level ``get_logger(...)`` calls at import time do not materialize —
    and thereby cache — a logger against structlog's default (unconfigured)
    renderer. Materialization happens on first log call, by which point
    :func:`configure_logging` has run.
    """
    if name:
        return structlog.get_logger(logger_name=name)  # type: ignore[no-any-return]
    return structlog.get_logger()  # type: ignore[no-any-return]


def _normalize_logger_key(
    _logger: object, _name: str, event_dict: structlog.types.EventDict
) -> structlog.types.EventDict:
    """Rename the native ``logger_name`` initial value to the shared ``logger`` key."""
    if "logger_name" in event_dict and "logger" not in event_dict:
        event_dict["logger"] = event_dict.pop("logger_name")
    return event_dict


def _add_git_sha(git_sha: str) -> structlog.types.Processor:
    """Return a processor that stamps every event with the build's git SHA."""

    def processor(
        _logger: object, _name: str, event_dict: structlog.types.EventDict
    ) -> structlog.types.EventDict:
        event_dict.setdefault("git_sha", git_sha)
        return event_dict

    return processor


def _orjson_dumps(obj: Any, **_kwargs: Any) -> str:
    """JSON serializer backed by orjson, returning ``str`` as structlog expects."""
    import orjson

    return orjson.dumps(obj).decode("utf-8")


__all__ = [
    "bind_contextvars",
    "clear_contextvars",
    "configure_logging",
    "get_logger",
    "unbind_contextvars",
]
