"""Typer CLI application root.

Note: this module deliberately does NOT use ``from __future__ import
annotations``. Typer resolves parameter types at runtime to build the CLI, and
stringized annotations break that resolution (bool/str options are
mis-detected). Real annotations are required here.
"""

import json
from typing import Annotated

import typer

from swingscan import __version__
from swingscan.config import get_settings

app = typer.Typer(
    name="swingscan",
    help="SwingScan — AI Swing Trading Scanner operational CLI.",
    no_args_is_help=True,
    add_completion=False,
)


@app.command()
def version() -> None:
    """Print the application version."""
    typer.echo(__version__)


@app.command()
def config(
    show_secrets: Annotated[
        bool,
        typer.Option(help="Reveal secret values instead of masking them."),
    ] = False,
) -> None:
    """Print the resolved configuration as JSON (secrets masked by default)."""
    settings = get_settings()
    dumped: object = settings.model_dump(mode="json")
    if not show_secrets:
        dumped = _mask_secrets(dumped)
    typer.echo(json.dumps(dumped, indent=2, sort_keys=True))


@app.command()
def serve(
    host: Annotated[str, typer.Option(help="Bind host.")] = "0.0.0.0",
    port: Annotated[int, typer.Option(help="Bind port.")] = 8000,
    reload: Annotated[bool, typer.Option(help="Enable autoreload (development).")] = False,
) -> None:
    """Run the API server with uvicorn."""
    import uvicorn

    uvicorn.run(
        "swingscan.main:app",
        host=host,
        port=port,
        reload=reload,
        log_config=None,  # we configure logging ourselves
    )


def _mask_secrets(obj: object) -> object:
    """Recursively mask keys that look secret in a config dump."""
    secret_markers = ("secret", "api_key", "password", "token")
    if isinstance(obj, dict):
        masked: dict[str, object] = {}
        for key, value in obj.items():
            if any(marker in key.lower() for marker in secret_markers) and value not in (None, ""):
                masked[key] = "***"
            else:
                masked[key] = _mask_secrets(value)
        return masked
    if isinstance(obj, list):
        return [_mask_secrets(item) for item in obj]
    return obj


if __name__ == "__main__":  # pragma: no cover
    app()
