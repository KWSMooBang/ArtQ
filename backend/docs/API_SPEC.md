# ArtQ Backend API Spec (Draft)

Related docs: [ARCHITECTURE.md](ARCHITECTURE.md) · [DATA_MODEL.md](DATA_MODEL.md)

This is not a full OpenAPI spec, but an endpoint-level planning document to sequence implementation. The actual spec should follow FastAPI's auto-generated `/docs` (Swagger UI).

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

## Daily Pick (F6)

| Method | Path | Description |
|---|---|---|
| GET | `/daily-pick` | Fetch today's single pick (Redis cache first) |

## Common Conventions

- Pagination: `page` (1-based), `page_size` (default 20, max 100); responses include `total`, `has_next`
- Error format standardized as: `{ "error": { "code": "...", "message": "..." } }`
- Auth: none in v1 (all endpoints public). Introduce an `Authorization` header once personalization is added
- CORS: configured to allow access from the Flutter app (considering both mobile and web builds)
