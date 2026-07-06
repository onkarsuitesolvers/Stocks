"""Exception handlers that render errors into the canonical envelope.

The API must never leak stack traces or ad-hoc error shapes. Every exception is
mapped to::

    { "error": { "code": "...", "message": "...", "details": {...} } }

- :class:`~swingscan.errors.AppError` subclasses carry their own code/status.
- FastAPI/Starlette ``HTTPException`` is mapped to a generic envelope.
- Pydantic ``RequestValidationError`` becomes ``validation_failed`` with the
  field errors in ``details``.
- Anything else becomes a 500 ``internal_error`` — logged with the traceback but
  never exposed to the client.
"""

from __future__ import annotations

from http import HTTPStatus
from typing import Any

import orjson
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response

from swingscan.errors import AppError
from swingscan.logging import get_logger

_logger = get_logger("swingscan.errors")


def _json(status: int, body: dict[str, Any]) -> Response:
    return Response(
        content=orjson.dumps(body),
        status_code=status,
        media_type="application/json",
    )


async def _handle_app_error(_request: Request, exc: AppError) -> Response:
    if exc.status >= HTTPStatus.INTERNAL_SERVER_ERROR:
        _logger.error("app_error", code=exc.code, message=exc.message, exc_info=exc)
    else:
        _logger.info("app_error", code=exc.code, message=exc.message)
    return _json(exc.status, exc.to_dict())


async def _handle_http_exception(_request: Request, exc: StarletteHTTPException) -> Response:
    code = HTTPStatus(exc.status_code).phrase.lower().replace(" ", "_")
    body = {"error": {"code": code, "message": str(exc.detail), "details": {}}}
    return _json(exc.status_code, body)


async def _handle_validation_error(_request: Request, exc: RequestValidationError) -> Response:
    body = {
        "error": {
            "code": "validation_failed",
            "message": "The request failed validation.",
            "details": {"errors": exc.errors()},
        }
    }
    return _json(HTTPStatus.UNPROCESSABLE_ENTITY, body)


async def _handle_unexpected(_request: Request, exc: Exception) -> Response:
    _logger.error("unhandled_exception", exc_info=exc)
    body = {
        "error": {
            "code": "internal_error",
            "message": "An unexpected error occurred.",
            "details": {},
        }
    }
    return _json(HTTPStatus.INTERNAL_SERVER_ERROR, body)


def install_error_handlers(app: FastAPI) -> None:
    """Register every exception handler on the FastAPI app."""
    app.add_exception_handler(AppError, _handle_app_error)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _handle_validation_error)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, _handle_unexpected)


__all__ = ["install_error_handlers"]
