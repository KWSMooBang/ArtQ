# Session Progress Log

## Current State

**Last Updated:** 2026-07-10
**Active Feature:** feat-103 - Geo Search API (DONE)
**Branch:** feat/backend/feat-103-geo-search (stacked on feat-102 → feat-101)

## Status

### What's Done (feat-103)

- [x] **`GET /events/nearby`** (F3) with two mutually-exclusive modes:
  - **radius**: `lat,lng,radius_km` → `ST_DWithin(Venue.geom, point::geography, radius_km*1000)`, ordered nearest-first by `ST_Distance`
  - **bounds**: `sw_lat,sw_lng,ne_lat,ne_lng` → `ST_Intersects(Venue.geom, ST_MakeEnvelope(...)::geography)`
  - plus `type`/`status` filters, `limit` cap (default 200, max 500)
- [x] **No pagination** — map re-queries per viewport. Returns `NearbyEventsResponse{items,count,capped}`; `capped` computed by fetching `limit+1` and trimming.
- [x] **`VenueSummary` gained `lat`/`lng`** so the shared `EventListItem` carries map-marker coordinates (list + map use one shape, per API_SPEC "reuse the list schema").
- [x] **Route ordering**: `/nearby` declared before `/{event_id}` so it isn't parsed as a UUID path param.
- [x] `repository.find_nearby` (geo query, venue eager-load, geom-not-null), `service.find_nearby` (mode validation → 400, capped), router with Query validation (`radius_km` gt=0, `limit` 1–500).
- [x] **Tests** (+8 → 46 total): `test_events_geo.py` — mode selection/validation (400s), capped detection, and route-not-shadowed wiring.

### What's In Progress

- (none) — feature complete

### What's Next

1. **feat-104** Curation API (Curation/CurationItem models + GET /curations, /curations/{id}) — depends on feat-102.
2. **feat-105** AI Ask/Vision, **feat-106** Daily Pick — depend on feat-102.
3. **feat-107** AWS infra/CI-CD — depends on feat-001.

## Blockers / Risks

- [ ] **Only culture_portal venues have coordinates** (708 geo-capable events); KOPIS venues have null geom so they don't appear in map results until geocoded. A geocoding backfill (venue name/address → coords) would populate KOPIS venues — additive, no schema change.
- [ ] `region` list filter remains a loose `ilike` (see feat-102 notes).

## Decisions Made (feat-103)

- **Coordinates live on `VenueSummary`** (not a separate map schema) so list and map reuse `EventListItem` — matches API_SPEC "results reuse the same event schema as the list endpoint".
- **Cap, don't paginate** the map endpoint — `capped` flag tells the client to cluster (frontend API_INTEGRATION.md caps ~200/viewport).
- **`/nearby` before `/{event_id}`** in the router to avoid the UUID-path collision (regression-guarded by `test_nearby_route_not_shadowed_by_detail`).
- **Mode validation in the service** (exactly one of radius/bounds; partial or both → 400 BAD_REQUEST).

## Files Modified This Session (feat-103)

- `app/domain/events/schemas.py` — `lat`/`lng` on `VenueSummary`; new `NearbyEventsResponse`
- `app/domain/events/repository.py` — `find_nearby` (PostGIS ST_DWithin / ST_Intersects)
- `app/domain/events/service.py` — `find_nearby` (mode validation, capped)
- `app/domain/events/router.py` — `/nearby` route (before `/{event_id}`)
- `app/tests/test_events_geo.py` — new
- `feature_list.json` — feat-103 → done

## Evidence of Completion

- [x] Lint clean: `uv run ruff check .`
- [x] Tests: `uv run pytest` → 46 passed
- [x] Standard path: `./init.sh` → green
- [x] **Live against real PostGIS (708 geo-capable events):** radius 2km @ 국립민속박물관 → 64 nearest-first with venue coords; radius 20km limit=3 → capped; bounds Seoul → 200 (cap) capped=true; bounds+type=exhibition → 123 all exhibition; nationwide+limit=5 → capped; no-mode/both-modes/partial-radius → 400 BAD_REQUEST; radius_km=-1 → 422; detail route still 200; OpenAPI lists /events/nearby.

## Notes for Next Session

- Run the API: `docker compose up -d db redis && uv run alembic upgrade head && uv run uvicorn app.main:app --reload`. db_data volume holds ~3953 events (708 with coordinates), so /events, /events/{id}, and /events/nearby all return real data. Swagger at `/docs`.
- **Local running server caveat:** the docker `backend-app-1` container image was built at feat-102 and does NOT include feat-103. Rebuild (`docker compose build app && docker compose up -d app`) or use the uvicorn dev server to serve the latest code.
- Git: PRs #1 (feat-101→main) and #2 (feat-102→feat-101) are open. feat-103 is stacked on feat-102; base its PR on the feat-102 branch, retargeting up the stack as each merges.
