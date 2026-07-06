# ArtQ Screen Specification (SCREENS.md)

Related docs: [PRODUCT.md](PRODUCT.md) · [ARCHITECTURE.md](ARCHITECTURE.md) · [API_INTEGRATION.md](API_INTEGRATION.md)

Global navigation defaults to 4 bottom tabs: **Home (List)**, **Map**, **Curation**, **AI**. Today's Pick is not a screen but a dialog shown on app launch (F6).

## 1. EventListScreen (F1)

- Entry: bottom tab "Home"
- Components:
  - Top category tabs (All / Exhibition / Performance)
  - Filters (region, status: ongoing/upcoming/ending soon)
  - Event card list (image, title, venue, dates, status badge)
  - Pull-to-refresh, infinite scroll (pagination)
- States:
  - Loading: skeleton cards
  - Empty: "no events match your filters" message + reset-filters button
  - Error: retry button
- Navigation: tap a card → EventDetailScreen

## 2. EventDetailScreen (F2)

- Entry: from EventListScreen, MapExploreScreen, CurationDetailScreen, or DailyPickDialog (tapping a card/marker)
- Components:
  - Image carousel
  - Title/venue/dates/time/price info
  - Mini-map of the venue (tapping it can jump to MapExploreScreen focused on that location)
  - Description text
  - Source attribution (link to the original data source)
  - "Book Now" button — if multiple ticketing providers exist, show a bottom sheet to choose one; if there's only one, open the external browser directly
  - "Ask AI" entry button (opens AIAssistantScreen with this event as context)
- States: loading/error follow the common pattern; if there's no booking link, disable the button and show a note

## 3. MapExploreScreen (F3)

- Entry: bottom tab "Map"
- Components:
  - Google Map (current-location marker + event markers, clustering in dense areas)
  - Top search/filter bar (same category/status filters as F1)
  - Bottom sliding-up list: events within the current map viewport (same data as EventListScreen, reusing the card UI)
  - "My location" button
- States:
  - Location permission denied: show the map at a default location (e.g., centered on Seoul), with a permission-notice banner at the top
  - No events in viewport: empty-state message in the bottom list
- Interaction: on camera idle, re-query by bounds (debounced); tapping a marker scrolls the bottom list to the matching card + shows a mini preview

## 4. CurationListScreen / CurationDetailScreen (F4)

- Entry: bottom tab "Curation"
- List components: cards with cover image + title + short description
- Detail components: curation title/description + ordered list of included event cards, each navigating to EventDetailScreen
- States: loading/empty (no published curations)/error follow the common pattern

## 5. AIAssistantScreen (F5)

- Entry: bottom tab "AI", or from EventDetailScreen with a specific event as context
- Components:
  - Top mode switch: Text question / Ask with a photo
  - Text mode: chat-style UI (input box + answer bubbles); if there's an event context, show a reference-event chip at the top
  - Photo mode: capture via camera or pick from gallery → upload → show the analysis result (description text) as a card
  - Loading: typing indicator/skeleton
- Error handling: distinct, clear messages and retry actions for network failure, image upload failure, and camera permission denial

## 6. DailyPickDialog (F6)

- Trigger: on app start, if the locally stored "last shown date" isn't today, fetch `/daily-pick` and show it
- Components: today's artwork/artist/performance image + short description + "See details" (navigates to EventDetailScreen if a related event exists) + close button
- On failure: skip silently (never block the app-start flow)

## Shared Components

- `LoadingView`, `ErrorView` (with a retry callback), `EmptyView` (customizable message)
- `EventCard` — shared across EventListScreen, MapExploreScreen's bottom list, and CurationDetailScreen
