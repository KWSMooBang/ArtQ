# Session Progress Log

## Current State

**Last Updated:** 2026-07-08
**Active Feature:** feat-101 - External Data Sync Pipeline (DONE)
**Branch:** feat/backend/feat-101-external-data-sync

## Status

### What's Done

- [x] **Models** `app/domain/events/models.py`: `Venue`, `Event` (PostGIS geography geom, JSONB images/booking_links, `(source, source_id)` unique key, indexes on venue_id/status/type/dates). Introduced here because the sync upserts straight into the DB; feat-102 layers the read API on top.
- [x] **Migration** `alembic/versions/0001_initial_events.py`: enables PostGIS, creates `event_type`/`event_status` enums (create_type=False + explicit create to avoid double CREATE TYPE), both tables, GIST index on geom. Reversible (downgrade/upgrade round-trip verified live).
- [x] **Normalized schemas** `schemas.py` (`NormalizedEvent`/`NormalizedVenue`/`BookingLink`) + **status** `status.py` (`derive_status`, KST-anchored `today_kst`, 7-day ending-soon window).
- [x] **Integrations** `integrations/base.py` (SourceClient/Mapper protocols), `kopis/` (XML client + mapper, performance type), `culture_portal/` (data.go.kr JSON client + mapper, exhibition type). Parsing split into pure `parse_list` staticmethods for network-free tests.
- [x] **Repository** `repository.py`: venue find-or-create (normalized name+address match, ST_MakePoint geom), event upsert via `INSERT ... ON CONFLICT` with `xmax=0` insert-detection, bulk `refresh_statuses` (CASE cast to enum type).
- [x] **Job** `jobs/sync_events.py`: `run_sync` orchestrates fetch→map→dedupe→upsert→status refresh; per-source failure isolation (rollback + continue), Redis metrics (`sync:last_success/last_count:<source>`), `build_specs_from_settings` skips keyless sources, `python -m app.jobs.sync_events` entrypoint.
- [x] **Tests** (22 total): status, KOPIS parse/map, Culture Portal parse/map, sync-job orchestration (dedupe, failure isolation, metrics) with in-memory fakes.
- [x] httpx moved from dev group to runtime deps (clients use it at runtime).

### What's In Progress

- (none) — feature complete

### What's Next

1. **feat-102** Events List/Detail API — Venue/Event models already exist; add schemas/repository queries/router/service + pagination/filtering.
2. **feat-107** AWS Infra & CI/CD (also depends only on feat-001).

## Blockers / Risks

- [x] ~~Real source schemas unverified~~ — RESOLVED. Keys issued; ran the sync live against both APIs (3953 events synced). KOPIS field names were correct as-built. Real-API quirks found + fixed (see Decisions).
- [ ] **Culture Portal `period2` returns a fixed 10 records/page** (numOfRows ignored) → ~105 requests to pull all 1050. Fine for an hourly batch, but if a lighter-weight full pull is needed later, look for a bulk/other operation. Also: no description/price/booking-link/detail-URL fields on this endpoint (source_url stays null for culture_portal).
- [ ] Venue matching is exact-normalized (name+address) only; fuzzy similarity + operator review queue deferred (noted in EXTERNAL_INTEGRATIONS.md). KOPIS venues have no coordinates (geom null); only culture_portal supplies gpsX/gpsY.
- [ ] `postgis/postgis:16-3.4` is amd64-only; runs under emulation on Apple Silicon (harmless warning).

## Decisions Made

- **Event/Venue models live in feat-101, not feat-102**: the sync upserts into the DB, and feat-101 depends only on feat-001, so the models + first migration must land here. feat-102 builds query/API on top. (feature_list's feat-102 "includes Venue/Event models" wording predates this ordering.)
- **Batch scheduling deferred to deployment (feat-107)**: shipped the job as a standalone `python -m app.jobs.sync_events` entrypoint (run-once), not wired into an in-process APScheduler in the web app — avoids the multi-task duplication caveat in DEPLOYMENT.md. EventBridge-triggered one-off ECS task is the intended production trigger.
- **Sync metrics in Redis, not a DB table**: "minimal operational metrics" per the doc; lightweight keys, no schema.
- **Insert-vs-update detection via `xmax=0`** in the ON CONFLICT RETURNING clause (needs `literal_column`, not `func.xmax()`).
- **Real-API integration quirks (found by running live, keys issued 2026-07-08):**
  - KOPIS 400s intermittently on deep pages under load → added `integrations/http.py::get_with_retry` (retry + backoff) and made paginators keep already-collected pages on a late-page failure (only a first-page failure is fatal).
  - Culture Portal (data.go.kr B553457/cultureinfo `period2`) is **XML-only** — `_type=json` → HTTP 406. Client rewritten to parse XML.
  - Its page param is **`PageNo` (capital P)**; the documented lowercase `pageNo` (and `cPage`/`page`) are silently ignored (every page returns the same first 10). It also ignores `numOfRows` and returns a fixed ~10/page, so pagination is driven by `<totalCount>` + empty-page.
  - Culture Portal real fields: `seq,title,place,area,sigungu,startDate,endDate,thumbnail,gpsX(lng)/gpsY(lat),realmName`. Type derived from `realmName` (전시→exhibition else performance). No url/price/description on this endpoint.

## Files Modified This Session

- `pyproject.toml` — httpx → runtime deps
- `alembic/env.py` — import events models; `alembic/versions/0001_initial_events.py` — new
- `app/domain/events/{enums,schemas,status,models,repository}.py` — new
- `app/integrations/base.py`, `app/integrations/http.py` (retry helper), `app/integrations/kopis/{client,mapper}.py`, `app/integrations/culture_portal/{client,mapper}.py` — new
- `app/jobs/sync_events.py` — new
- `app/tests/{test_status,test_kopis,test_culture_portal,test_sync_job}.py` — new
- `feature_list.json` — feat-101 → done

## Evidence of Completion

- [x] Lint clean: `uv run ruff check .`
- [x] Tests: `uv run pytest` → 22 passed
- [x] Standard path: `./init.sh` → green
- [x] Live migration: `alembic upgrade head` applied against docker PostGIS; reversible downgrade/upgrade round-trip
- [x] Live sync path (synthetic): dedupe 5→4, created 4 / venues 3 (shared venue reused), all 4 statuses correct, geom populated, idempotent re-run, Redis metrics
- [x] **Live sync against REAL APIs (keys issued):** 3953 events synced (kopis 2903 + culture_portal 1050), 1261 venues (435 with geom from real gpsX/gpsY), type/status distributions sane, **idempotent** (3rd run: 0 created / all updated), Redis metrics `sync:last_count:{kopis=2903,culture_portal=1050}` written

## Notes for Next Session

- Run the sync manually: `docker compose up -d db redis && uv run alembic upgrade head && uv run python -m app.jobs.sync_events`. Real KOPIS + Culture Portal keys are already in local `.env` (gitignored) and the sync pulls ~3953 events. Without keys, both sources are skipped with a warning.
- feat-102 should reuse `Event`/`Venue` models and the geo GIST index; API response schemas are separate from the `Normalized*` ingestion DTOs.
- Two live-only bugs were caught this session that unit fakes missed (xmax function vs system column; enum vs text comparison in status refresh) — keep exercising the real DB path when touching repository SQL.
