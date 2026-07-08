# ArtQ Backend Architecture

Related docs: [PRODUCT.md](PRODUCT.md) · [DATA_MODEL.md](DATA_MODEL.md) · [API_SPEC.md](API_SPEC.md) · [EXTERNAL_INTEGRATIONS.md](EXTERNAL_INTEGRATIONS.md) · [DEPLOYMENT.md](DEPLOYMENT.md)

## Tech Stack

- Framework: FastAPI (Python 3.12+)
- ORM: SQLAlchemy 2.0 (async) + Alembic migrations
- DB: PostgreSQL + PostGIS extension (geospatial queries, F3)
- Cache: Redis (list caching, today's-pick cache, batch job locks)
- Batch/Scheduler: APScheduler (external API sync, today's-pick selection). Job execution logic is kept decoupled from the scheduler so it can be swapped to Celery beat if volume grows. **Production caveat:** once deployed on ECS Fargate with multiple running tasks, an in-process scheduler would fire the same job on every task. See [DEPLOYMENT.md](DEPLOYMENT.md) for how batch triggers are isolated from the web service in production
- Auth: v1 allows anonymous access (no login). Add simple JWT-based auth later if personalization (favorites, etc.) is needed
- Deployment: Docker + docker-compose for local dev. Production target is AWS (ECS Fargate + RDS PostgreSQL/PostGIS + ElastiCache Redis) — see [DEPLOYMENT.md](DEPLOYMENT.md)

## Directory Structure (proposed)

```
backend/
  app/
    main.py                   # FastAPI app entrypoint
    core/
      config.py               # environment settings (pydantic-settings)
      database.py             # DB session/engine
      cache.py                # Redis client
    domain/
      events/                 # exhibition/performance domain (F1, F2, F3)
        models.py
        schemas.py
        repository.py
        router.py
        service.py
      curations/               # curation domain (F4)
      ai/                       # AI Q&A / image description domain (F5)
        provider/
          base.py             # AIProvider abstract interface
          # concrete implementations go here once a provider is chosen
        router.py
        service.py
      daily_pick/               # today's-pick domain (F6)
      geo/                       # shared geospatial search utilities
    integrations/
      kopis/                    # KOPIS Open API client + mapper
      culture_portal/           # Culture Portal Open API client + mapper
    jobs/
      sync_events.py             # external data sync batch
      pick_daily.py               # today's-pick selection batch
    tests/
  alembic/
  docs/
  init.sh
  feature_list.json
```

## Layering Principles

- Three-layer separation: `router` (FastAPI endpoint) → `service` (business logic) → `repository` (DB access)
- External API integrations are isolated under `integrations/`. `service` never calls `integrations` directly — it only consumes normalized domain models (e.g., `Event`)
- The AI provider is accessed only through the abstract interface (`ai/provider/base.py`). Once a provider is chosen, add `ai/provider/xxx.py` and switch via config — no other code needs to change

## Core Flows

### 1) Data Sync (F1)

1. `jobs/sync_events.py` runs on a schedule (e.g., hourly)
2. `integrations/kopis` and `integrations/culture_portal` each fetch raw data from their source
3. Raw records are mapped into the common normalized `Event` schema, deduplicated by `(source, source_id)`
4. Upsert into the DB, applying only the diff. A failing source is retried on the next cycle and its failure is logged

### 2) Map Search (F3)

- `GET /events/nearby?lat&lng&radius_km` or `bounds=(sw_lat,sw_lng,ne_lat,ne_lng)` parameters
- Query via PostGIS `ST_DWithin` / `ST_Contains`; results reuse the same event schema as the list endpoint (F1)

### 3) Booking Link (F2)

- `Event.booking_links` stores multiple entries like `[{provider: "interpark", url: "..."}]`
- On click, the backend only logs the click; the actual navigation (opening the external browser/deep link) is handled by the frontend — there is no in-house payment logic

### 4) AI Q&A / Image Description (F5)

- `POST /ai/ask {text, event_id?}` → delegates to `AIProvider.ask()`
- `POST /ai/vision {image}` → delegates to `AIProvider.describe_image()`
- Every request/response is stored in `AIQueryLog`. Since the provider is undecided, development proceeds against the interface plus a mock provider; wiring up the real provider is a separate feature
- Both endpoints sit behind a Redis-backed rate limit (per `session_id`/IP) since there's no auth to gate abuse — see [API_SPEC.md](API_SPEC.md#rate-limiting)

### 5) Today's Pick (F6)

- `jobs/pick_daily.py` runs daily at 00:10 **KST** (Asia/Seoul) — all date/time handling for this feature is anchored to KST regardless of server timezone, since "today" is a user-facing concept
- Selection logic (manual pick first, otherwise weighted random) writes to the `DailyPick` table and caches it in Redis for the day
- `GET /daily-pick` reads the cache first, falling back to the DB on a cache miss

## Extension Points (not decided now, but the interface is ready)

- Choosing and wiring the concrete AI provider
- Auth/personalization (favorites, notification subscriptions)
- Automated curation generation (AI-based)
- Swapping the scheduler for Celery (as job volume grows)
