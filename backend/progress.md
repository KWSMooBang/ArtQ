# Session Progress Log

## Current State

**Last Updated:** 2026-07-10
**Active Feature:** feat-104 - Curation API (DONE)
**Branch:** feat/backend/feat-104-curation-api (stacked on feat-103 → feat-102 → feat-101)

## Status

### What's Done (feat-104)

- [x] **Models** (`domain/curations/models.py`): `Curation` (title, description, cover_image, `published_at` nullable = draft, timestamps) + `CurationItem` (curation_id/event_id FKs cascade, `order`, note; unique `(curation_id, event_id)`). `Curation.items` relationship ordered by `order`.
- [x] **Migration 0002** (`down_revision=0001`): `curations` + `curation_items`, partial index on `published_at WHERE NOT NULL`, unique + FK indexes. Reversible (round-trip verified live).
- [x] **Schemas**: `CurationSummary` (list), `CurationDetail` + `CurationItemOut` (embeds the shared `EventListItem`), `CurationListResponse`.
- [x] **Repository**: `list_published` (published-only, newest-first, paginated + count), `get_published` (items → event → venue eager-load, published-only).
- [x] **Service**: maps ORM → schemas (reuses events' `_to_list_item`), `has_next`, 404 for missing/draft.
- [x] **Router** mounted at `/api/v1`: `GET /curations`, `GET /curations/{id}`.
- [x] **Dev seed** (`jobs/seed_curations.py`): builds 3 rule-based curations from existing events (ongoing exhibitions / ending-soon performances / upcoming performances), idempotent by title. Runnable via `python -m app.jobs.seed_curations`.
- [x] **Tests** (+7 → 53 total): `test_curations.py` — service mapping/pagination/404 (fakes) + endpoint routing/validation.

### What's In Progress

- (none) — feature complete

### What's Next

1. **feat-105** AI Ask/Vision API (mock provider + AIQueryLog + Redis rate limit) — depends on feat-102.
2. **feat-106** Daily Pick batch + API — depends on feat-102.
3. **feat-107** AWS infra/CI-CD is on a separate parallel branch (`feat/backend/feat-107-aws-infra`), based off feat-001 — independent of this events/curation stack.

## Blockers / Risks

- [ ] **No production curation-authoring path.** v1 has no auth/admin API, so curations are created via the dev seed or direct DB writes. Automated (AI) curation generation is a documented future extension (ARCHITECTURE.md), not built here.
- [ ] **"Personalized" curation is not per-user in v1.** True personalization needs auth/favorites (out of v1 scope); current curations are rule/theme-based and shown to everyone. Revisit when auth lands.
- [ ] Museum artwork APIs (Met/AIC/Harvard/MoMA/Cleveland/Whitney) were considered for feat-104 but deferred — see Decisions.

## Decisions Made (feat-104)

- **Event-based curations only for v1** (user decision, 2026-07-10). The goal is a curator for domestic+international **exhibitions/performances**, whose spine is the `Event` model. Museum **artwork** APIs are a different content type (individual objects, not exhibitions) and would need a separate `Artwork` model + polymorphic CurationItem — deferred to a future feature. Note: The Met/Cleveland expose only artworks (no exhibitions); AIC/Harvard/Whitney/MoMA have exhibition endpoints. Met/AIC/Cleveland need no key; Harvard needs a free key; MoMA needs OAuth2.
- **Curation detail reuses `EventListItem`** so clients render events identically in lists, map, and curations (API_SPEC "reuse the list schema").
- **Published-only + partial index.** Drafts (`published_at IS NULL`) are invisible to the public API; the list index is filtered to published rows.
- **Seed is a dev utility, not production.** Kept out of any scheduler; clearly separate from the (future) authoring/auto-curation path.

## Files Modified This Session (feat-104)

- `app/domain/curations/{models,schemas,repository,service,router}.py` — new
- `app/jobs/seed_curations.py` — new (dev seed)
- `alembic/versions/0002_curations.py` — new; `alembic/env.py` — register curations models
- `app/main.py` — mount curations router
- `app/tests/test_curations.py` — new
- `feature_list.json` — feat-104 → done

## Evidence of Completion

- [x] Lint clean: `uv run ruff check .`
- [x] Tests: `uv run pytest` → 53 passed
- [x] Standard path: `./init.sh` → green
- [x] **Live against real DB:** migrated to 0002; seeded 3 curations (30 items); `GET /curations` → total=3 newest-first, has_next=false; detail → 10 ordered items with embedded EventListItem (venue/thumbnail); missing → 404 NOT_FOUND; bad-uuid → 422; **draft (published_at NULL) excluded from list and 404 on detail**; migration 0002 downgrade→upgrade round-trip clean; OpenAPI exposes both endpoints.

## Notes for Next Session

- Run everything: `docker compose up -d db redis && uv run alembic upgrade head && uv run python -m app.jobs.seed_curations && uv run uvicorn app.main:app --reload`. db_data volume holds ~3953 events; seed creates 3 demo curations. Swagger at `/docs`.
- The `order` column is a SQL keyword (auto-quoted by SQLAlchemy); keep that in mind if hand-writing SQL.
- Branch topology: events stack is 101→102→103→104 (stacked PRs #1/#2/#3 open, #4 pending). feat-107 (AWS infra) is a separate branch off feat-001 — don't branch app features off it.
