# estate-api-stub

> **Dev-only.** A small stand-in for the real Smartes backend, so the AI
> service has something to talk to. When the AI feature merges into the
> real Smartes app, port these pieces in and delete this folder.

Built with NestJS + Prisma + Postgres (the same stack as Smartes).

## What it does

| Endpoint | Guard | Purpose |
|---|---|---|
| `GET /api/ai/config` | `AiKeyGuard` (x-ai-key) | Estates, cameras, zones, enrolled people. The AI service polls this every 60s. |
| `POST /api/ai/alerts` | `HmacGuard` (x-ai-key + HMAC signature) | Saves an alert to `SecurityAlert`. |

Database models live in [prisma/schema.prisma](prisma/schema.prisma):
`Estate`, `Camera`, `Person` (enrolled faces), `SecurityAlert`.

## What to port into the real Smartes app

1. The `Person` model + an **admin screen to upload a resident/staff photo** (with consent tick-box).
2. `GET /api/ai/config` and `POST /api/ai/alerts` with both guards.
3. Push notification to guards when an alert arrives (not built yet).
4. A guard dashboard listing `PENDING` alerts with snapshots, and buttons for
   *Real threat* / *False alarm* (the `status` and `falseAlarmReason` columns already exist).

## Run it

```bash
cp .env.example .env        # then set AI_KEY, HMAC_SECRET
docker compose up -d        # local Postgres on port 5432 (matches .env.example)
pnpm install
npx prisma generate         # builds the Prisma client
npx prisma db push          # creates the tables from prisma/schema.prisma
pnpm start:dev              # http://localhost:3000
```

Any Postgres works: put its `postgres://...` URL in `DATABASE_URL`.

**`Error: Unauthorized` when connecting?** The database rejected the
credentials. Temporary Prisma Postgres databases from `npx create-db` are
deleted after 24 hours unless claimed in the Prisma Console. Use the local
docker database above, or create a new database and copy its fresh URL.
Never share a screenshot of `.env`: if you did, rotate the password.

`AI_KEY` and `HMAC_SECRET` must match `apps/ai/.env`.

For a quick demo you don't need this at all. Use the Python mock instead
(`uvicorn src.api.mock_server:app --port 3000` in `apps/ai`); see the root README.
