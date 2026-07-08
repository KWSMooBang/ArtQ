# ArtQ Frontend Architecture (Flutter)

Related docs: [PRODUCT.md](PRODUCT.md) · [SCREENS.md](SCREENS.md) · [API_INTEGRATION.md](API_INTEGRATION.md) · [DEPLOYMENT.md](DEPLOYMENT.md)

## Tech Stack

- Framework: Flutter (Dart 3.x, null-safety)
- State management: Riverpod (`flutter_riverpod` + `riverpod_generator`)
- Routing: `go_router`
- Networking: `dio` + `retrofit`, models via `freezed` + `json_serializable`
- Maps: `google_maps_flutter` + `geolocator` (current location), `google_maps_cluster_manager` or a similar clustering package (for dense marker areas)
- Images: `image_picker` (camera/gallery), for AI image-description uploads
- Local storage: `shared_preferences` (simple flags like last-shown date for Today's Pick), `hive` (list/detail cache, optional)
- Link launching: `url_launcher` (external ticketing deep links)
- Notifications: in-app popup only for v1. Leave room to add `firebase_messaging` later for push expansion

## Folder Structure (feature-first)

```
frontend/
  lib/
    main.dart
    core/
      network/
        api_client.dart        # dio instance, interceptors (logging/error mapping)
      router/
        app_router.dart        # go_router route definitions
      theme/
        app_theme.dart
      widgets/
        loading_view.dart
        error_view.dart
        empty_view.dart
    features/
      events/                  # F1, F2
        data/                  # DTOs, API calls
        domain/                # entities, repository interfaces
        presentation/
          event_list_screen.dart
          event_detail_screen.dart
          widgets/
      map/                      # F3
        presentation/
          map_explore_screen.dart
      curation/                 # F4
        presentation/
          curation_list_screen.dart
          curation_detail_screen.dart
      ai_assistant/              # F5
        presentation/
          ai_assistant_screen.dart
      daily_pick/                # F6
        presentation/
          daily_pick_dialog.dart
  docs/
  init.sh
  feature_list.json
```

- Each feature is split into `data / domain / presentation` layers (mirroring the backend's router/service/repository layering so both sides evolve together as the API spec changes)
- Shared UI states (loading/empty/error) live in `core/widgets` for reuse

## State Management Principles

- Compose Riverpod `Provider`/`AsyncNotifier` per screen; wrap every API call in `AsyncValue<T>` so loading/error/data states are handled consistently across screens
- The map viewport (F3) and the list (F1) need to share state, so `MapExploreScreen` owns a provider for "current query condition" (bounds or location+radius) that the list widget subscribes to

## Networking

- `api_client.dart` configures the base URL, timeouts, and a common error interceptor
- The backend error format `{ "error": { "code", "message" } }` is converted into a common exception type so the UI can branch on `code`
- Details in [API_INTEGRATION.md](API_INTEGRATION.md)

### Anonymous Session ID

The backend accepts an optional `session_id` on `/ai/ask`, `/ai/vision` (used for rate limiting and query-log grouping — see backend [API_SPEC.md](../../backend/docs/API_SPEC.md)). Since v1 has no login:

- Generate a UUID once on first app launch and persist it in `shared_preferences`
- Reuse the same ID for the lifetime of the install; it is not tied to a user account and is never used for anything beyond rate limiting / log correlation
- `api_client.dart` attaches it automatically to AI requests so feature code never has to pass it explicitly

## Map Integration (F3)

- Request location permission on app start (map exploration must still work with a default location if permission is denied — it should never be a hard blocker)
- On camera idle (map pan/zoom finished), extract the current bounds and re-query `/events/nearby` (debounced)
- Cluster markers for readability/performance in dense areas

## AI Screen Integration (F5)

- Combine text question and photo upload into a single screen (tab or toggle) to keep the entry point simple
- Show a skeleton/typing indicator while waiting for a response to soften the perceived latency
- Resize images client-side before upload (avoid uploading oversized originals)

## Today's Pick Popup (F6)

- On app start, call `/daily-pick` and compare against the "last shown date" stored in `shared_preferences`; show the dialog if today hasn't been shown yet
- Silently skip the popup on network failure (never block app startup)

## Theme/Design

- Start with a simple light theme matching a culture/art service tone; dark mode is out of scope for v1

## Platform Setup Checklist (feat-001 / feat-203 / feat-205)

Native-side configuration that doesn't show up in Dart code but blocks the corresponding feature if skipped:

- **Google Maps API keys**: separate keys for Android and iOS, each restricted (Android: SHA-1 + package name; iOS: bundle ID) per platform in the Google Cloud Console. Injected via `--dart-define` / native config, never hardcoded in the repo
- **Location permission strings** (F3): `NSLocationWhenInUseUsageDescription` in `Info.plist`, `ACCESS_FINE_LOCATION`/`ACCESS_COARSE_LOCATION` in `AndroidManifest.xml`, both with a user-facing description of why the app needs it ("찾기 위해 위치가 필요해요" style copy, to be finalized with product copy)
- **Camera/photo library permission strings** (F5): `NSCameraUsageDescription`, `NSPhotoLibraryUsageDescription` in `Info.plist`; `CAMERA` permission in `AndroidManifest.xml`
- These are required before `feat-203` (Map Explore Screen) and `feat-205` (AI Assistant Screen) can be meaningfully tested on-device, even though they're not tracked as their own `feature_list.json` entries
