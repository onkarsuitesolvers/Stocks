"""Enable ``python -m swingscan`` to run the CLI."""

from __future__ import annotations

from swingscan.cli.main import app

if __name__ == "__main__":  # pragma: no cover
    app()
