# Session Progress Log

## Current State

**Last Updated:** 2026-07-08
**Active Feature:** feat-001 - Project Setup (DONE)

## Status

### What's Done

- [x] `pyproject.toml` (uv, Python 3.12), ruff + pytest config, dev deps
- [x] `app/core/`: `config.py` (pydantic-settings ← env), `database.py` (async SQLAlchemy engine/session + `Base`), `cache.py` (async Redis client), `errors.py` (standardized `{error:{code,message}}` envelope)
- [x] `app/main.py`: FastAPI app, lifespan (disposes engine + Redis), CORS, exception handlers, unprefixed health router mounted
- [x] `GET /health`: DB + Redis liveness → 200 healthy / 503 degraded (unprefixed, ALB target-group path)
- [x] Directory skeleton per ARCHITECTURE.md: `domain/{events,curations,ai/provider,daily_pick,geo}`, `integrations/{kopis,culture_portal}`, `jobs`
- [x] Async Alembic setup (`alembic.ini`, `alembic/env.py` reading `settings.database_url`, `script.py.mako`, empty `versions/`)
- [x] `docker-compose.yml` (postgis/postgis:16-3.4 + PostGIS init script, redis:7, app), `Dockerfile` (uv), `.dockerignore`
- [x] Tests: `app/tests/test_health.py` (health 200 + `/api/v1/health` 404), `conftest.py` with fake DB/Redis dependency overrides

### What's In Progress

- (none) — feature complete

### What's Next

1. **feat-101** External Data Sync Pipeline (KOPIS/Culture Portal clients, normalization, dedupe/upsert) — depends on feat-001
2. Or **feat-107** AWS Infra & CI/CD — also depends only on feat-001

## Blockers / Risks

- [ ] `postgis/postgis:16-3.4` is amd64-only; on Apple Silicon it runs under emulation (works, slower first boot). Compose logs a platform-mismatch warning — harmless. Pin `platform: linux/amd64` if the warning is noisy.

## Decisions Made

- **Health returns 503 (not 200) when a dependency is down**: `/health` is the ALB target group check, so a degraded DB/Redis should mark the task unhealthy. Body always reports per-check booleans.
- **GeoAlchemy2 added to deps now**: PostGIS ORM support needed by F3 (feat-103); cheap to include at scaffold time.
- **B008 ruff rule ignored**: FastAPI `Depends()` default-arg pattern is intentional.
- **Config defaults to local values**: `Settings` has working defaults so tests/imports run without a `.env`; real values come from `.env` (local) or ECS secrets (prod).

## Files Modified This Session

- `pyproject.toml`, `Dockerfile`, `.dockerignore`, `docker-compose.yml`, `alembic.ini` — new
- `alembic/env.py`, `alembic/script.py.mako`, `alembic/versions/.gitkeep` — new
- `docker/initdb/01-postgis.sql` — new
- `app/main.py`, `app/health.py` — new
- `app/core/{__init__,config,database,cache,errors}.py` — new
- `app/domain/**`, `app/integrations/**`, `app/jobs/__init__.py` — package skeleton
- `app/tests/{__init__,conftest,test_health}.py` — new
- `feature_list.json` — feat-001 → done + evidence

## Evidence of Completion

- [x] Tests pass: `uv run pytest` → `2 passed`
- [x] Lint clean: `uv run ruff check .` → no errors
- [x] App imports: `python -c "import app.main"` → OK
- [x] Standard path: `./init.sh` → green
- [x] Live integration: `docker compose up` → `curl localhost:8000/health` → 200 `{"status":"ok","checks":{"database":true,"redis":true}}` (real Postgres+PostGIS + Redis)

## Notes for Next Session

- App entrypoint: `uv run uvicorn app.main:app --reload`. Local stack: `docker compose up` (copy `.env.example` → `.env` first).
- Domain models subclass `app.core.database.Base`; register their modules in `alembic/env.py` (see the commented import there) before `alembic revision --autogenerate`.
- No migrations exist yet — first one lands with feat-102 (Event/Venue models), which must also `CREATE EXTENSION postgis` in-migration for RDS (compose enables it via init script locally only).
