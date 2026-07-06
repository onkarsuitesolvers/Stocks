# 08 — Deployment (going live)

This guide takes SwingScan from "tests pass locally" to "running on a public
domain with HTTPS". It uses [`docker-compose.prod.yml`](../docker-compose.prod.yml)
and Caddy (automatic Let's Encrypt certificates).

## What actually runs in production

Three containers:

| Service    | Role                                              | Public? |
|------------|---------------------------------------------------|---------|
| `caddy`    | TLS termination + reverse proxy (ports 80/443)    | yes     |
| `api`      | FastAPI / uvicorn backend                          | no (internal `:8000`) |
| `frontend` | Next.js standalone server                          | no (internal `:3000`) |

> **No database yet.** The API is currently stateless — the persistence layer
> exists (`swingscan/db/`) but is not wired into the request path, so `/scan`,
> `/backtests`, and `/symbols` compute in-memory. Postgres/Redis are therefore
> **not** part of the production stack. When persistence is wired in, add a
> `postgres` service to `docker-compose.prod.yml` and set `DATABASE_URL` on the
> `api` service (see [`docs/02-database-schema.md`](02-database-schema.md)).

## Prerequisites

- A Linux server with a public IP (any $5–12/mo VPS: Hetzner, DigitalOcean,
  Vultr, AWS Lightsail…), Docker + the Compose plugin installed.
- A domain name with a DNS **A record** (and **AAAA** if you have IPv6)
  pointing at the server's IP.
- Ports **80** and **443** open in the firewall.

## Deploy

```bash
# 1. Clone on the server
git clone <your-repo-url> swingscan && cd swingscan

# 2. Create the production env file
cp .env.prod.example .env.prod
#    Edit .env.prod and set at minimum:
#      DOMAIN=yourdomain.com
#      CORS_ORIGINS=https://yourdomain.com
#      SECRET_KEY=$(openssl rand -hex 32)

# 3. Build and start
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build

# 4. Watch it come up (Caddy fetches a certificate on first hit)
docker compose -f docker-compose.prod.yml logs -f
```

Visit `https://yourdomain.com`. Caddy provisions the certificate automatically
the first time the domain is reached over HTTPS.

## Verify

```bash
curl -fsS https://yourdomain.com/healthz     # -> {"status":"ok"} (proxied to api)
curl -fsS https://yourdomain.com/version     # -> build/version info
```

The dashboard's BackendStatus widget calls `/version`; if it shows green, the
frontend → Caddy → api path is working end to end.

## Updating a running deployment

```bash
git pull
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

## Operational notes

- **Docs are disabled in production.** `/docs` and `/redoc` return 404 when
  `ENVIRONMENT=production` (by design). Use `/openapi.json` if you need the spec.
- **`/metrics` is not exposed publicly.** The Caddyfile deliberately does not
  route it. Scrape it over the internal Docker network from a Prometheus
  container, or add an authenticated matcher if you must expose it.
- **Secrets** live only in `.env.prod` on the server, which is gitignored.
  Rotate `SECRET_KEY` by editing the file and restarting the `api` service.
- **Market data.** Yahoo (the default) is free and unofficial/rate-limited —
  fine to launch with. For reliability, set a paid provider key in `.env.prod`
  (`PROVIDERS__POLYGON_API_KEY=…` etc.) and switch
  `PROVIDERS__DEFAULT_PROVIDER`.

## Alternative: managed platform (no server to manage)

The same two Dockerfiles deploy unchanged on Render, Railway, or Fly.io as two
services (`backend/Dockerfile`, `frontend/Dockerfile`). Set the frontend's
`API_PROXY_TARGET` to the backend's internal URL and the same env vars from
`.env.prod.example`. You get push-to-deploy and TLS without running Caddy
yourself, at a somewhat higher cost.
