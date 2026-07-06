"""Tests for the error taxonomy."""

from __future__ import annotations

from http import HTTPStatus

import pytest

from swingscan import errors


def test_base_app_error_envelope() -> None:
    err = errors.AppError()
    body = err.to_dict()
    assert body["error"]["code"] == "internal_error"
    assert body["error"]["message"]  # a human-readable message is present
    assert body["error"]["details"] == {}


def test_not_found_defaults() -> None:
    err = errors.NotFoundError()
    assert err.code == "not_found"
    assert err.status == HTTPStatus.NOT_FOUND


def test_custom_message_and_details() -> None:
    err = errors.NotFoundError("no such symbol", details={"symbol_id": 42})
    body = err.to_dict()
    assert body["error"]["message"] == "no such symbol"
    assert body["error"]["details"] == {"symbol_id": 42}


@pytest.mark.parametrize(
    ("cls", "code", "status"),
    [
        (errors.ValidationFailedError, "validation_failed", 422),
        (errors.InvalidCredentialsError, "invalid_credentials", 401),
        (errors.TokenExpiredError, "token_expired", 401),
        (errors.PermissionDeniedError, "permission_denied", 403),
        (errors.RateLimitedError, "rate_limited", 429),
        (errors.ConflictError, "conflict", 409),
        (errors.ProviderUnavailableError, "provider_unavailable", 503),
        (errors.MLModelUnavailableError, "ml_model_unavailable", 503),
        (errors.FeatureFlagDisabledError, "feature_flag_disabled", 403),
    ],
)
def test_error_codes_and_statuses(cls: type[errors.AppError], code: str, status: int) -> None:
    err = cls()
    assert err.code == code
    assert err.status == status


def test_all_errors_are_app_errors() -> None:
    for name in errors.__all__:
        obj = getattr(errors, name)
        if isinstance(obj, type) and issubclass(obj, errors.AppError):
            assert issubclass(obj, errors.AppError)


def test_error_codes_are_unique() -> None:
    codes = [
        getattr(errors, name).code
        for name in errors.__all__
        if isinstance(getattr(errors, name), type)
        and issubclass(getattr(errors, name), errors.AppError)
    ]
    assert len(codes) == len(set(codes)), "duplicate error codes detected"
