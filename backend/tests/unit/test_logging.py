"""Tests for logging configuration.

These specifically exercise INFO-level emission because a filtering logger can
hide processor bugs when tests run at WARNING.
"""

from __future__ import annotations

import logging

from swingscan.config import Environment, Settings
from swingscan.logging import bind_contextvars, clear_contextvars, configure_logging, get_logger


def test_configure_and_emit_json_at_info(capfd) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(environment=Environment.DEVELOPMENT, log_level="INFO", log_format="json")
    configure_logging(settings)
    log = get_logger("swingscan.test")
    log.info("hello", answer=42)
    err = capfd.readouterr().err
    assert '"event"' in err or '"event":' in err
    assert "hello" in err
    assert "swingscan.test" in err  # logger name is present
    assert "git_sha" in err


def test_console_format_does_not_raise() -> None:
    settings = Settings(log_level="DEBUG", log_format="console")
    configure_logging(settings)
    log = get_logger("swingscan.test")
    log.debug("debug-line")
    log.warning("warn-line")


def test_contextvars_appear_in_output(capfd) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(log_level="INFO", log_format="json")
    configure_logging(settings)
    clear_contextvars()
    bind_contextvars(request_id="req-xyz")
    try:
        get_logger("swingscan.test").info("with-context")
    finally:
        clear_contextvars()
    err = capfd.readouterr().err
    assert "req-xyz" in err


def test_stdlib_bridge_is_rendered(capfd) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(log_level="INFO", log_format="json")
    configure_logging(settings)
    logging.getLogger("thirdparty.lib").info("stdlib-line")
    err = capfd.readouterr().err
    assert "stdlib-line" in err
