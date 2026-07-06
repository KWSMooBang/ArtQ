# Frontend ↔ Backend API Integration Rules

Related docs: [ARCHITECTURE.md](ARCHITECTURE.md) · [SCREENS.md](SCREENS.md) · backend [API_SPEC.md](../../backend/docs/API_SPEC.md)

## Screen ↔ Endpoint Mapping

| Screen | Endpoint(s) used |
|---|---|
| EventListScreen | `GET /events` |
| EventDetailScreen | `GET /events/{event_id}`, (optional) `POST /events/{event_id}/booking-click` |
| MapExploreScreen | `GET /events/nearby` |
| CurationListScreen | `GET /curations` |
| CurationDetailScreen | `GET /curations/{curation_id}` |
| AIAssistantScreen (text) | `POST /ai/ask` |
| AIAssistantScreen (photo) | `POST /ai/vision` |
| DailyPickDialog | `GET /daily-pick` |

## General Rules

- Base URL is separated per environment (dev/staging/prod) and injected via build config (e.g., `--dart-define`), never hardcoded
- Map the error response `{ "error": { "code", "message" } }` into a common `ApiException` so upper layers can branch on `code` (e.g., show EmptyView on `NOT_FOUND`, ErrorView otherwise)
- Timeouts: 10s for regular queries; AI endpoints (`/ai/ask`, `/ai/vision`) get a longer timeout (30s+) given expected response latency
- Retries: auto-retry once on network errors (timeout, connection error) only; never retry on 4xx

## Pagination

- `GET /events` and `GET /events/nearby` use `page`/`page_size`. The client stops loading more on infinite scroll once `has_next` is false
- The map screen re-queries on every viewport change rather than paginating, so instead cap the "max results per viewport" (e.g., 200) and rely on clustering when the cap is exceeded

## Map Viewport Query Debounce

- `MapExploreScreen` waits 300-500ms after camera idle before calling `/events/nearby` (avoids excessive API calls during panning)

## AI Request Handling

- Resize/compress images client-side before `/ai/vision` (e.g., max dimension 1280px)
- Cancel in-flight requests when the user navigates away (dio `CancelToken`)

## Today's Pick Cache Rule

- Cache the `/daily-pick` response locally along with the date. On repeated launches the same day, the local cache is sufficient to decide whether to show the popup — no need to re-fetch
