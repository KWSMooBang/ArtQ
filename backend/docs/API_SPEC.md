# ArtQ Backend API Spec (Draft)

Related docs: [ARCHITECTURE.md](ARCHITECTURE.md) · [DATA_MODEL.md](DATA_MODEL.md)

This is not a full OpenAPI spec, but an endpoint-level planning document to sequence implementation. The actual spec should follow FastAPI's auto-generated `/docs` (Swagger UI).

All application endpoints are versioned under the `/api/v1` prefix (e.g., `/api/v1/events`), except `/health` which stays unprefixed for simplicity in load balancer / container orchestration health checks.

## System

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Liveness/readiness check — returns 200 once the app can reach the DB and Redis. Used as the ALB target group health check path (see [DEPLOYMENT.md](DEPLOYMENT.md)). No `/api/v1` prefix |

## Events (F1, F2, F3)

| Method | Path | Description |
|---|---|---|
| GET | `/events` | List query. query: `type`(exhibition/performance), `region`, `status`(ongoing/upcoming/ending_soon), `page`, `page_size` |
| GET | `/events/{event_id}` | Detail lookup |
| GET | `/events/nearby` | Map-based lookup. query: `lat`,`lng`,`radius_km` or `sw_lat`,`sw_lng`,`ne_lat`,`ne_lng`(bounds), plus the same `type`/`status` filters |
| POST | `/events/{event_id}/booking-click` | Logs a booking-link click (optional, for analytics) |

## Curations (F4)

| Method | Path | Description |
|---|---|---|
| GET | `/curations` | List of published curations |
| GET | `/curations/{curation_id}` | Curation detail (includes its list of events) |

## AI (F5)

| Method | Path | Description |
|---|---|---|
| POST | `/ai/ask` | body: `{text, event_id?, session_id?}` → text-based Q&A |
| POST | `/ai/vision` | multipart: `image`, `session_id?` → image-based description |

- Both endpoints respond via the mock provider while the real provider is undecided; the response schema (`response_text`, `related_links`, etc.) stays fixed regardless of provider swap
- Response latency can be significant, so the client must clearly show a loading state (see frontend [SCREENS.md](../../frontend/docs/SCREENS.md))
- Both endpoints are rate-limited (no auth exists to gate abuse) — see "Rate Limiting" below

## Daily Pick (F6)

| Method | Path | Description |
|---|---|---|
| GET | `/daily-pick` | Fetch today's single pick (Redis cache first) |

## Common Conventions

- Pagination: `page` (1-based), `page_size` (default 20, max 100); responses include `total`, `has_next`
- Error format standardized as: `{ "error": { "code": "...", "message": "..." } }`
- Auth: none in v1 (all endpoints public). Introduce an `Authorization` header once personalization is added
- CORS: configured to allow access from the Flutter app (considering both mobile and web builds)

## Rate Limiting

Since v1 has no auth, `/ai/ask` and `/ai/vision` are open to anyone and carry real cost risk once a paid AI provider is wired in (see [ARCHITECTURE.md](ARCHITECTURE.md)). Applied only to the `/ai/*` endpoints for now:

- Key: `session_id` if present, otherwise client IP
- Limit: fixed-window counter in Redis (e.g., 20 requests / 10 minutes per key — exact numbers tunable, not load-tested yet)
- On limit exceeded: `429` with `{ "error": { "code": "RATE_LIMITED", "message": "..." } }`
- Implemented as a FastAPI dependency on the `ai` router so it's trivial to extend to other endpoints later if abuse shows up elsewhere
