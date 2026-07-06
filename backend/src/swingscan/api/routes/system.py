"""System routes: liveness, readiness, and version.

- ``GET /healthz`` — liveness. Returns 200 as long as the process is up.
- ``GET /readyz``  — readiness. Runs dependency checks (DB, Redis) and returns
  200 only when the app can serve traffic; 503 otherwise. In Phase 0 the checks
  are registered but no external dependency is required, so it reports the check
  registry and overall status.
- ``GET /version`` — build metadata (git SHA, environment, version).

Readiness checks are pluggable: later phases register a DB ping and a Redis ping
via :func:`register_readiness_check`.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from http import HTTPStatus

from fastapi import APIRouter, Response
from pydantic import BaseModel

from swingscan import __version__
from swingscan.api.deps import SettingsDep

router = APIRouter(tags=["system"])

# A readiness check is an async callable returning (ok, detail).
ReadinessCheck = Callable[[], Awaitable[tuple[bool, str]]]
_readiness_checks: dict[str, ReadinessCheck] = {}


def register_readiness_check(name: str, check: ReadinessCheck) -> None:
    """Register a named readiness check. Idempotent per name."""
    _readiness_checks[name] = check


def clear_readiness_checks() -> None:
    """Remove all registered readiness checks (used in tests)."""
    _readiness_checks.clear()


class HealthResponse(BaseModel):
    status: str


class ReadinessResponse(BaseModel):
    status: str
    checks: dict[str, str]


class VersionResponse(BaseModel):
    name: str
    version: str
    environment: str
    git_sha: str


@router.get("/healthz", response_model=HealthResponse, summary="Liveness probe")
async def healthz() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/readyz", response_model=ReadinessResponse, summary="Readiness probe")
async def readyz(response: Response) -> ReadinessResponse:
    checks: dict[str, str] = {}
    all_ok = True
    for name, check in _readiness_checks.items():
        try:
            ok, detail = await check()
        except Exception as exc:
            ok, detail = False, f"error: {exc}"
        checks[name] = "ok" if ok else detail
        all_ok = all_ok and ok

    if not all_ok:
        response.status_code = HTTPStatus.SERVICE_UNAVAILABLE

    return ReadinessResponse(status="ok" if all_ok else "degraded", checks=checks)


@router.get("/version", response_model=VersionResponse, summary="Build metadata")
async def version(settings: SettingsDep) -> VersionResponse:
    return VersionResponse(
        name=settings.app_name,
        version=__version__,
        environment=settings.environment.value,
        git_sha=settings.git_sha,
    )


__all__ = ["clear_readiness_checks", "register_readiness_check", "router"]
