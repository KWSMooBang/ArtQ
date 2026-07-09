# Session Progress Log

## Current State

**Last Updated:** 2026-07-09
**Active Feature:** feat-102 - Events List/Detail API (DONE)
**Branch:** feat/backend/feat-102-events-api (off feat/backend/feat-101-external-data-sync)

## Status

### What's Done (feat-102)

- [x] **API response schemas** (`domain/events/schemas.py`, new `*Out` section): `VenueOut`, `VenueSummary`, `EventListItem` (light, thumbnail = images[0]), `EventOut` (full detail), `EventListResponse` (items/total/page/page_size/has_next). Built from ORM via `from_attributes`; kept separate from the `Normalized*` ingestion DTOs.
- [x] **Repository read queries** (`repository.py`): `list_events(type_/region/status, page, page_size)` → `(rows, total)` with venue eager-load (`selectinload`), filter join on `Venue.region ilike`, order by `start_date nulls_last, id`; `get_event(id)`.
- [x] **Service** (`service.py`, new): `EventService` — `list_events` (has_next = page*page_size < total, ORM→schema), `get_event` (404 if missing), `log_booking_click` (validates event, logs + Redis `booking_click:{id}` incr).
- [x] **Router** (`router.py`, new): `GET /events` (Query filters + page/page_size with ge/le validation), `GET /events/{id}`, `POST /events/{id}/booking-click`. Mounted under `settings.api_prefix` (/api/v1) in `main.py`.
- [x] **Semantic error codes** (`core/errors.py`): status→code map (404→NOT_FOUND, 422→VALIDATION_ERROR, ...) so clients can branch on `code` (frontend API_INTEGRATION.md).
- [x] **Tests** (+15 → 38 total): `test_events_service.py` (pagination/mapping/404, fakes), `test_events_api.py` (routing/validation/error-envelope via ASGI with overridden service).

### What's In Progress

- (none) — feature complete

### What's Next

1. **feat-103** Geo Search API — `GET /events/nearby` (PostGIS ST_DWithin/bounds). Venue.geom + GIST index already exist; reuse EventListItem/response shape. Frontend caps ~200 results/viewport (no pagination on map).
2. **feat-104** Curation API, **feat-105** AI, **feat-106** Daily Pick (all depend on feat-102).

## Blockers / Risks

- [ ] `region` filter is a substring `ilike` on `Venue.region`; source values are inconsistent ("서울" vs "서울특별시") so matching is loose by design. A normalized region code table would tighten this (noted in EXTERNAL_INTEGRATIONS.md items-to-confirm).
- [ ] List order is `start_date asc nulls_last` — fine for now; revisit if product wants "ending soon first" or relevance ordering.
- [ ] booking-click has no persistent store (Redis counter + log only), matching DATA_MODEL (no click table). Add a table if analytics needs history.

## Decisions Made

- **Models reused from feat-101, no new migration** — feat-102 is read-only over existing `events`/`venues`.
- **List item is lighter than detail** — `EventListItem` omits description/price/full booking_links and exposes a single `thumbnail`; detail (`EventOut`) is the full record. Keeps list payloads small for infinite scroll.
- **Semantic error codes** introduced now (needed for the 404 detail path; frontend branches on `NOT_FOUND`).
- **booking-click returns 202** (accepted, fire-and-forget analytics), body `{provider?, url?}` optional.

## Files Modified This Session (feat-102)

- `app/domain/events/schemas.py` — added API `*Out` schemas
- `app/domain/events/repository.py` — added `list_events`/`get_event`
- `app/domain/events/service.py` — new
- `app/domain/events/router.py` — new
- `app/core/errors.py` — semantic status→code map
- `app/main.py` — mount events router under /api/v1
- `app/tests/test_events_service.py`, `app/tests/test_events_api.py` — new
- `feature_list.json` — feat-102 → done

## Evidence of Completion

- [x] Lint clean: `uv run ruff check .`
- [x] Tests: `uv run pytest` → 38 passed
- [x] Standard path: `./init.sh` → green
- [x] **Live API against real DB (3953 events in the docker volume):** list total=3953 + correct pagination/has_next; filters type=exhibition(422)/performance(3531), status=ongoing(666), region=서울(1670); detail returns full payload incl. venue lat/lng + images + source; 404→NOT_FOUND, bad-uuid→422; booking-click→202 + Redis counter; last page has_next=false; OpenAPI lists all 3 endpoints.

## Notes for Next Session

- Run the API: `docker compose up -d db redis && uv run alembic upgrade head && uv run uvicorn app.main:app --reload`. The db_data volume still holds ~3953 synced events, so the list/detail endpoints return real data immediately. Swagger at `/docs`.
- feat-103 (`/events/nearby`) should reuse `EventListItem`/`EventListResponse` and query `Venue.geom` (ST_DWithin for radius, ST_MakeEnvelope/ST_Contains for bounds); KOPIS venues have null geom so they won't appear in geo results until geocoded — only culture_portal venues currently have coordinates.
- Git: PR #1 (feat-101) is open against main. This branch (feat-102) is stacked on feat-101; when opening its PR, base it on feat-101's branch until #1 merges, then it can retarget main.
