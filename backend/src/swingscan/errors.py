"""Canonical application error taxonomy.

Every error that can reach the API boundary is a subclass of :class:`AppError`.
Each carries a stable machine-readable ``code`` (documented in
``docs/03-api-design.md``), an HTTP status, a human ``message``, and an optional
``details`` mapping. The API error handler renders these into the single error
envelope::

    { "error": { "code": "...", "message": "...", "details": {...} } }

Business/domain code raises these; the HTTP layer never invents ad-hoc error
shapes.
"""

from __future__ import annotations

from http import HTTPStatus
from typing import Any


class AppError(Exception):
    """Base class for all application errors.

    Subclasses set :attr:`code` and :attr:`status`. Instances may override the
    default message and attach structured ``details``.
    """

    code: str = "internal_error"
    status: int = HTTPStatus.INTERNAL_SERVER_ERROR
    message: str = "An unexpected error occurred."

    def __init__(
        self,
        message: str | None = None,
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message or self.message
        self.details: dict[str, Any] = details or {}
        super().__init__(self.message)

    def to_dict(self) -> dict[str, Any]:
        """Render the error into the canonical envelope body."""
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details,
            }
        }


# ---------------------------------------------------------------------------
# 4xx — client errors
# ---------------------------------------------------------------------------


class ValidationFailedError(AppError):
    code = "validation_failed"
    status = HTTPStatus.UNPROCESSABLE_ENTITY
    message = "The request failed validation."


class NotFoundError(AppError):
    code = "not_found"
    status = HTTPStatus.NOT_FOUND
    message = "The requested resource was not found."


class ConflictError(AppError):
    code = "conflict"
    status = HTTPStatus.CONFLICT
    message = "The request conflicts with the current state of the resource."


class InvalidCredentialsError(AppError):
    code = "invalid_credentials"
    status = HTTPStatus.UNAUTHORIZED
    message = "Invalid email or password."


class TokenExpiredError(AppError):
    code = "token_expired"
    status = HTTPStatus.UNAUTHORIZED
    message = "The authentication token has expired."


class TokenRevokedError(AppError):
    code = "token_revoked"
    status = HTTPStatus.UNAUTHORIZED
    message = "The authentication token has been revoked."


class PermissionDeniedError(AppError):
    code = "permission_denied"
    status = HTTPStatus.FORBIDDEN
    message = "You do not have permission to perform this action."


class RateLimitedError(AppError):
    code = "rate_limited"
    status = HTTPStatus.TOO_MANY_REQUESTS
    message = "Rate limit exceeded. Please retry later."


class FeatureFlagDisabledError(AppError):
    code = "feature_flag_disabled"
    status = HTTPStatus.FORBIDDEN
    message = "This feature is not enabled."


# ---------------------------------------------------------------------------
# Domain-specific
# ---------------------------------------------------------------------------


class SymbolNotActiveError(AppError):
    code = "symbol_not_active"
    status = HTTPStatus.CONFLICT
    message = "The symbol is not active."


class ScanRunIncompleteError(AppError):
    code = "scan_run_incomplete"
    status = HTTPStatus.CONFLICT
    message = "The scan run has not completed yet."


class BacktestStillRunningError(AppError):
    code = "backtest_still_running"
    status = HTTPStatus.CONFLICT
    message = "The backtest is still running."


class AlertChannelNotConfiguredError(AppError):
    code = "alert_channel_not_configured"
    status = HTTPStatus.CONFLICT
    message = "The requested alert channel is not configured."


class MLModelUnavailableError(AppError):
    code = "ml_model_unavailable"
    status = HTTPStatus.SERVICE_UNAVAILABLE
    message = "No active ML model is available."


# ---------------------------------------------------------------------------
# 5xx — dependency / upstream errors
# ---------------------------------------------------------------------------


class ProviderUnavailableError(AppError):
    code = "provider_unavailable"
    status = HTTPStatus.SERVICE_UNAVAILABLE
    message = "The market data provider is unavailable."


class ProviderRateLimitedError(AppError):
    code = "provider_rate_limited"
    status = HTTPStatus.SERVICE_UNAVAILABLE
    message = "The market data provider rate-limited the request."


__all__ = [
    "AppError",
    "AlertChannelNotConfiguredError",
    "BacktestStillRunningError",
    "ConflictError",
    "FeatureFlagDisabledError",
    "InvalidCredentialsError",
    "MLModelUnavailableError",
    "NotFoundError",
    "PermissionDeniedError",
    "ProviderRateLimitedError",
    "ProviderUnavailableError",
    "RateLimitedError",
    "ScanRunIncompleteError",
    "SymbolNotActiveError",
    "TokenExpiredError",
    "TokenRevokedError",
    "ValidationFailedError",
]
