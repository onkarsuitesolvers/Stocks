"""FastAPI application factory and process entrypoint.

``create_app`` builds and returns a fully-wired :class:`~fastapi.FastAPI`
instance. Keeping construction in a factory (rather than a module-level global)
means tests can build isolated apps with overridden settings, and the ASGI
server target (``swingscan.main:app``) is just one call to the factory.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import orjson
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from swingscan import __version__
from swingscan.api.errors_handler import install_error_handlers
from swingscan.api.metrics import metrics_endpoint
from swingscan.api.middleware import RequestContextMiddleware
from swingscan.api.routes import system
from swingscan.api.v1 import router as v1_router
from swingscan.config import Settings, get_settings
from swingscan.logging import configure_logging, get_logger

_logger = get_logger("swingscan.app")


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan: startup and shutdown hooks.

    Phase 0 logs startup/shutdown. Later phases open the DB engine, Redis pool,
    and register readiness checks here, and close them on shutdown.
    """
    settings: Settings = app.state.settings
    # Register providers and discover scanners at startup.
    from swingscan.providers.bootstrap import bootstrap_providers
    from swingscan.scanners.registry import load_all_scanners

    bootstrap_providers(settings)
    scanner_count = len(load_all_scanners())
    _logger.info(
        "app.startup",
        environment=settings.environment.value,
        version=__version__,
        scanners=scanner_count,
    )
    try:
        yield
    finally:
        _logger.info("app.shutdown")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and return a configured FastAPI application."""
    settings = settings or get_settings()
    configure_logging(settings)

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="AI Swing Trading Scanner & Pattern Recognition Platform API.",
        default_response_class=ORJSONResponse,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        openapi_url="/openapi.json",
        lifespan=_lifespan,
    )
    app.state.settings = settings

    # Middleware — order matters: request-context is outermost so it wraps
    # everything and always records timing/metrics.
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    install_error_handlers(app)

    # System routes at the root.
    app.include_router(system.router)
    # Metrics endpoint (not part of the versioned API).
    app.add_route("/metrics", metrics_endpoint, methods=["GET"])
    # Versioned API.
    app.include_router(v1_router, prefix=settings.api_v1_prefix)

    return app


def _orjson_response_default(obj: object) -> object:  # pragma: no cover - orjson hook
    raise TypeError(f"Type is not JSON serializable: {type(obj).__name__}")


# The ASGI target used by uvicorn/gunicorn: ``swingscan.main:app``.
app = create_app()


def _ensure_orjson_available() -> None:
    # Touch orjson so a missing dependency fails fast at import rather than at
    # first serialization under load.
    _ = orjson.dumps({"ok": True})


_ensure_orjson_available()


__all__ = ["app", "create_app"]
