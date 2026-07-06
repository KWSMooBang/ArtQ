# ArtQ Product Requirements (PRODUCT.md)

## One-line Definition

A culture/art curator app that lets users browse ongoing exhibitions and performances in real time, discover nearby events on a map, and go deeper through AI curation and Q&A.

## Target Users

- People in their 20s-40s who are interested in exhibitions/performances but find it tedious to search for information
- Users who spontaneously want to find "what's nearby to see" while near a museum/theater
- First-time visitors who want an explanation after taking a photo of an artwork

## Core Feature Set

1. List of ongoing exhibitions/performances (F1)
2. Detail view + booking link (F2)
3. Map-based nearby/viewport exploration (F3)
4. Curation content (F4)
5. AI Q&A + artwork photo description (F5)
6. "Today's Pick" (artwork/artist/performance) popup (F6)

Each feature maps to `feat-1xx` in `feature_list.json` (see "Feature ID Mapping" below).

## Confirmed Key Design Decisions

| Item | Decision |
|---|---|
| Exhibition/performance data source | Integration with public/external APIs (KOPIS, Culture Portal, etc.) — not manually entered |
| Map SDK | Google Maps |
| Booking scope | No in-house payment/reservation. Deep-link to external ticketing sites only |
| AI Q&A / image description | Provider TBD. Backend designed with a swappable abstraction; mock/undecided implementation for now |

## Feature Requirements Summary

### F1. List of Ongoing Exhibitions/Performances

- Data source: public/external API integration (KOPIS - Korea Performing Arts Box Office Information System, Ministry of Culture, Sports and Tourism's Culture Portal Open API, etc.). Details in [EXTERNAL_INTEGRATIONS.md](EXTERNAL_INTEGRATIONS.md)
- List supports filters by category (exhibition/performance), region, and period (ongoing/upcoming/ending soon)
- Freshness: batch sync at least once a day, hourly if possible

### F2. Detail View + Booking

- Detail info: venue, period, time, price, images, description, location (map)
- Booking: no in-house payment. Deep-link out to external ticketing providers (Interpark, Yes24, Ticketlink, KOPIS booking link, etc.)
- Source attribution required (source link must be shown per data policy)

### F3. Map-based Exploration

- Map SDK: Google Maps (Flutter `google_maps_flutter`)
- Supports both radius search around the user's current location and "search this area" (viewport bounds-based) when panning/zooming
- Backend accepts a lat/lng bounds/radius query and performs a geospatial search (PostGIS recommended, see [DATA_MODEL.md](DATA_MODEL.md))

### F4. Curation

- Content that groups exhibitions/performances by theme (e.g., "Worth seeing this weekend", "By artist")
- Initially designed so an operator can compose curations manually, but the service layer is decoupled so it can later expand to AI-generated curation
- One curation references multiple events (exhibitions/performances) as a collection

### F5. AI Q&A / Photo Description

- AI provider is still undecided — the backend is designed as a swappable abstraction layer (`AIProvider.ask(text)`, `AIProvider.describe_image(image)`)
- Text Q&A: answers questions about a specific exhibition/artwork/artist
- Image description: analyzes a photo the user took/uploaded and provides artist/movement/description
- Query logs are stored (for quality improvement and usage monitoring)

### F6. Today's Pick Popup

- Shown once per app launch/day: "Today's artwork/artist/performance" popup
- Candidates are selected by a daily midnight batch job on the server (manual pick takes priority, otherwise a weighted-random rule)
- Designed to allow future push-notification expansion (in-app popup on launch is enough for v1)

## Feature ID Mapping (`feature_list.json`)

- `feat-101`: Data sync pipeline (infrastructure for F1)
- `feat-102`: Event list/detail API (F1, F2)
- `feat-103`: Geospatial search API (F3)
- `feat-104`: Curation API (F4)
- `feat-105`: AI Q&A/image description API (F5)
- `feat-106`: Daily pick batch + API (F6)

## Out of Scope (v1)

- Building an in-house payment/booking system
- Social features (follow, community, comments)
- Multi-language support (Korean only for v1)
- Real-time push notifications (in-app popup only for v1)

## Backend-specific Concerns

- Multiple external data sources (KOPIS, Culture Portal, etc.) make event deduplication/normalization strategy important → [EXTERNAL_INTEGRATIONS.md](EXTERNAL_INTEGRATIONS.md)
- Geospatial query performance (PostGIS indexing)
- Adapter pattern to allow swapping the AI provider
- Retry/alerting strategy when batch sync fails
