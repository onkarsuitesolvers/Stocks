# SwingScan Frontend

Next.js (app router) + TypeScript + TailwindCSS UI for the AI Swing Trading
Scanner platform.

## Requirements

- Node.js 20+
- The backend running at `http://localhost:8000` (see `../backend`)

## Setup

```bash
cd frontend
npm install
```

## Run

```bash
npm run dev        # http://localhost:3000
```

`/api/*` requests are proxied to the backend (configurable via `API_PROXY_TARGET`).

## Quality gates

```bash
npm run typecheck   # tsc --noEmit (strict)
npm run lint        # next lint
npm run format:check
npm run test        # vitest unit tests
npm run test:e2e    # playwright (needs the app running)
npm run build       # production build (standalone output)
```

## Layout

```
src/
├── app/                 # app-router pages (dashboard, scanner, symbols, …)
├── components/
│   └── layout/          # AppShell, Sidebar, TopBar, ThemeToggle, ThemeScript
├── lib/                 # api client, theme helpers
└── styles/              # global CSS + theme tokens
```

Phase 0 ships the app shell, theme system (light/dark, no-flash), a typed API
client, and a dashboard that reports live backend connectivity. Charts, the
scanner table, and live signals arrive in Phases 4–6.
