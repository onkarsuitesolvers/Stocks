# SwingScan Backend

FastAPI + Celery backend for the AI Swing Trading Scanner platform.

## Requirements

- Python 3.11+
- [uv](https://github.com/astral-sh/uv) (recommended) or Poetry
- Redis and PostgreSQL (via `docker compose` from the repo root)

## Setup

```bash
cd backend
uv venv
uv pip install -e ".[dev]"
```

## Run

```bash
# API server (development, autoreload)
uv run swingscan serve --reload

# or via uvicorn directly
uv run uvicorn swingscan.main:app --reload
```

The API is served at http://localhost:8000. Interactive docs at
http://localhost:8000/docs (disabled in production).

## CLI

```bash
uv run swingscan version          # print version
uv run swingscan config           # print resolved config (secrets masked)
uv run swingscan serve            # run the API
```

## Quality gates

```bash
uv run ruff check .               # lint
uv run ruff format --check .      # format check
uv run mypy                       # type check (strict)
uv run pytest                     # tests
uv run pytest --cov=swingscan     # tests with coverage
```

## Layout

See [`docs/04-folder-structure.md`](../docs/04-folder-structure.md) for the full
package map. In Phase 0 the implemented modules are:

```
src/swingscan/
├── config.py          # Pydantic settings
├── logging.py         # structlog configuration
├── errors.py          # canonical error taxonomy
├── constants.py       # shared enums & constants
├── main.py            # FastAPI app factory
├── api/
│   ├── metrics.py     # Prometheus registry
│   ├── errors_handler.py
│   ├── middleware/    # request-context middleware
│   ├── routes/        # system routes (health, version)
│   └── v1/            # versioned API router
└── cli/               # Typer CLI
```
