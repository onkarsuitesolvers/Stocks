"""Tests for the Typer CLI."""

from __future__ import annotations

import json

from typer.testing import CliRunner

from swingscan import __version__
from swingscan.cli.main import app

runner = CliRunner()


def test_version_command() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert __version__ in result.stdout


def test_config_command_masks_secrets() -> None:
    result = runner.invoke(app, ["config"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["auth"]["secret_key"] == "***"


def test_config_command_show_secrets_flag() -> None:
    result = runner.invoke(app, ["config", "--show-secrets"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    # With the flag, the (masked-by-pydantic) SecretStr value is shown, not our "***".
    assert payload["auth"]["secret_key"] != "***"


def test_no_args_shows_help() -> None:
    result = runner.invoke(app, [])
    # `no_args_is_help=True` renders help; click exits with a non-zero usage code.
    assert "Usage" in result.output
    assert "config" in result.output
