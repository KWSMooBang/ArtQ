# ArtQ Product Requirements (PRODUCT.md)

> The backend-side document at `backend/docs/PRODUCT.md` contains the same content. This document adds the screen/UX perspective for building the Flutter app.

## One-line Definition

A culture/art curator app that lets users browse ongoing exhibitions and performances in real time, discover nearby events on a map, and go deeper through AI curation and Q&A.

## Target Users

- People in their 20s-40s who are interested in exhibitions/performances but find it tedious to search for information
- Users who spontaneously want to find "what's nearby to see" while near a museum/theater
- First-time visitors who want an explanation after taking a photo of an artwork

## Core Feature → Screen Mapping

| Feature | Screen (details in [SCREENS.md](SCREENS.md)) |
|---|---|
| F1. List of ongoing exhibitions/performances | EventListScreen |
| F2. Detail view + booking link | EventDetailScreen |
| F3. Map-based exploration | MapExploreScreen |
| F4. Curation | CurationListScreen, CurationDetailScreen |
| F5. AI Q&A + photo description | AIAssistantScreen |
| F6. Today's Pick popup | DailyPickDialog |

## Confirmed Key Design Decisions (Frontend Impact)

| Item | Decision | Frontend Impact |
|---|---|---|
| Map SDK | Google Maps | Use the `google_maps_flutter` package, requires an API key |
| Booking scope | Deep-link to external ticketing sites | No in-app payment screen. Navigate out via `url_launcher` |
| AI integration | Provider TBD, abstracted behind the backend API | Frontend only needs to know `/ai/ask` and `/ai/vision`; must handle loading UX for response latency |
| Data freshness | Backend syncs from external APIs in batch | A pull-to-refresh on cached lists is enough; no need for real-time sync on the client |

## Out of Scope (v1)

- In-app payment/booking
- Social features (follow, community)
- Multi-language support (Korean only for v1)
- Real-time push notifications (in-app popup only for v1)

## Frontend/UX-specific Concerns

- Syncing map (F3) and list (F1) state: UX where the bottom list updates based on the map viewport when the map is panned
- AI responses can take a while, so manage perceived latency with streaming/skeleton UI, etc.
- Avoid implying in-app payment on the booking button — make it clear the user is navigating to an external site
- The Today's Pick popup (F6) can feel intrusive if shown on every launch, so cap it to once per day, storing the last-shown date locally in addition to the server cache
- Provide clear error messaging for camera permission/image upload (F5) failures (permission denied, network errors)
