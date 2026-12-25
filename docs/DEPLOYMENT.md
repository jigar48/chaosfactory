# Deployment

## Public site (free, no server)

Videos, characters, Create, Studio and 3D preview. No accounts, no server rendering.

```bash
NEXT_PUBLIC_BASE_PATH=/chaosfactory NEXT_PUBLIC_SITE_URL=https://jigar48.github.io/chaosfactory npm run build
```

Publish `apps/web/out` with `scripts/publish_site.sh`, which pushes it to the `gh-pages` branch. In the repository settings choose Pages, "Deploy from a branch", `gh-pages`, `/ (root)`.

## Full production

```bash
cp .env.example .env
```

Fill in `CF_SECRET`, `POSTGRES_PASSWORD` and `CF_CORS`, then:

```bash
docker compose -f infrastructure/docker-compose.yml --env-file .env up --build -d
```

Put an HTTPS proxy in front of port 8000. Build the site with `NEXT_PUBLIC_API_URL` set to that address. Site and API must share a registrable domain, because the session cookie is `SameSite=Lax`. Migrations run when a process starts.

Create an administrator: 

```bash
docker compose -f infrastructure/docker-compose.yml --env-file .env exec api python -m chaosfactory admin you@example.com
```

**Scale:** add workers, not API processes. The rate limiter counts per API process; use a shared limiter in the proxy if you run several.

Set `FORWARDED_ALLOW_IPS` in `.env` to the proxy's address so that per-visitor limits work.

**Health:** `/api/health` (process), `/api/ready` (database, core, assets, FFmpeg, disk). An API container without the 3D library reports `assets: false`; that check matters on workers.

**Back up:** `pg_dump` and the `episodes` folder in the data volume, daily. Everything else can be rebuilt. **Restore:** load both and start; unfinished jobs return to the queue by themselves.

**AI writers** are off until their variables are set. Add a spending limit at the provider as well as `live_token_budget`.
