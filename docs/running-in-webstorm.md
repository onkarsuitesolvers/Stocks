# Running in WebStorm / IntelliJ / PyCharm

This repo ships shared run configurations under [`.run/`](../.run) that appear
automatically in the **Run/Debug configuration** dropdown when you open the
project root in any JetBrains IDE. No manual setup of the configs is needed.

> WebStorm is a JS/TS IDE: it runs the **frontend** natively. The **backend**
> configs below use *Shell Script* run configurations so they work in vanilla
> WebStorm **without the Python plugin**. A native Python config is also provided
> for those who install the plugin (or use PyCharm).

## 0. Open the project

Clone and open the repository **root** (`Stocks/`), not a subfolder — the run
configs use `$PROJECT_DIR$`-relative paths that assume the monorepo root.

The implementation currently lives on the `claude/swing-trading-scanner-platform-9rvq1n`
branch (until it is merged to `main`), so check that branch out first.

## 1. Prerequisites

- **Node.js 20+** and **npm** (for the frontend).
- **Python 3.11+** and [**uv**](https://github.com/astral-sh/uv) (for the backend).
- Optional: **Docker** for the full Postgres + Redis stack.

Set the project **Node interpreter** once (Settings → Languages & Frameworks →
Node.js) so the `Frontend (npm dev)` config resolves `node`.

## 2. The bundled run configurations

| Configuration | Type | What it does |
|---|---|---|
| **Backend setup (uv venv)** | Shell | One-time: `uv venv && uv pip install -e ".[dev]"` in `backend/`. Run this first. |
| **Backend API (uvicorn)** | Shell | Starts the API with autoreload at `http://localhost:8000`. |
| **Backend tests (pytest)** | Shell | Runs the backend test suite. |
| **Backend API (Python module)** | Python | Native run/debug (breakpoints). Needs the Python plugin + a `backend/.venv` interpreter. |
| **Frontend (npm dev)** | npm | Starts Next.js at `http://localhost:3000` (proxies `/api` → backend). |
| **Full Stack** | Compound | Runs *Backend API (uvicorn)* + *Frontend (npm dev)* together. |

## 3. First run

1. Run **Backend setup (uv venv)** once (creates `backend/.venv`).
2. Frontend deps: right-click `frontend/package.json` → **Run 'npm install'**.
3. Select **Full Stack** in the run dropdown and press ▶︎.
4. Open **http://localhost:3000/scanner**, enter a ticker, click **Run scan**
   (uses the offline synthetic provider — no API keys or database required).

## 4. Debugging the backend with breakpoints (optional)

1. Settings → Plugins → install **Python** (by JetBrains), restart.
2. Settings → Project → **Python Interpreter** → Add → **Existing** →
   `backend/.venv/bin/python`.
3. Use **Backend API (Python module)** and set breakpoints.

(In PyCharm Professional both sides are first-class and this step is unnecessary.)

## 5. Docker alternative

Enable the **Docker** plugin, connect a Docker daemon, then open
`docker-compose.yml` and click the ▶▶ icon in the gutter to bring up
Postgres + Redis + API + frontend.
