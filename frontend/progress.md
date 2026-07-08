# Session Progress Log

## Current State

**Last Updated:** 2026-07-08
**Active Feature:** feat-001 — Project Setup (DONE)

## Status

### What's Done

- [x] Scaffolded Flutter project in-place: `flutter create --org com.artq --project-name artq --platforms=ios,android`
- [x] Added + pinned dependencies compatible with the installed toolchain (Flutter 3.32.8 / Dart 3.8.1):
  - Runtime: `flutter_riverpod ^2.6.1`, `riverpod_annotation ^2.6.1`, `go_router ^14.6.2`, `dio ^5.7.0`, `retrofit ^4.4.2`, `freezed_annotation ^2.4.4`, `json_annotation`, `shared_preferences`, `url_launcher`, `uuid`, `image_picker`, `geolocator`, `google_maps_flutter`
  - Dev/codegen: `build_runner`, `riverpod_generator`, `retrofit_generator`, `freezed`, `json_serializable`
- [x] Established feature-first folder structure (`lib/core`, `lib/features/{events,map,curation,ai_assistant,daily_pick,home}`)
- [x] Wired core infrastructure:
  - `main.dart` — `ProviderScope` + `MaterialApp.router`, loads `SharedPreferences` at startup and injects it via provider override
  - `core/router/app_router.dart` — `StatefulShellRoute.indexedStack` with 4 bottom tabs (Home/Map/Curation/AI) + detail routes on root navigator
  - `core/network/` — `api_client.dart` (Dio + provider), `error_interceptor.dart` (maps backend `{error:{code,message}}` and transport failures → `ApiException`), `session_interceptor.dart` (attaches anonymous session id to `/ai/*`)
  - `core/session/session_id_store.dart` — install-scoped anonymous session id (uuid + shared_preferences)
  - `core/config/env.dart` — `API_BASE_URL` / `GOOGLE_MAPS_API_KEY` via `--dart-define`, request/AI timeouts
  - `core/theme/app_theme.dart` — light theme (M3, seeded)
  - `core/widgets/` — `LoadingView`, `ErrorView`, `EmptyView`
  - Placeholder screens for F1–F6 (each notes the feature that fills it in)

### What's Next

1. feat-201 Event List Screen (F1) — no other feature blocks it now that feat-001 is done
2. Native platform config still required before feat-203/feat-205 can be tested on-device (NOT tracked as separate feature_list entries — see docs/ARCHITECTURE.md › Platform Setup Checklist):
   - Google Maps API keys per platform (Android SHA-1 + package, iOS bundle id), injected via native config / `--dart-define`
   - Location permission strings (Info.plist `NSLocationWhenInUseUsageDescription`, AndroidManifest `ACCESS_FINE/COARSE_LOCATION`)
   - Camera/photo permission strings (Info.plist `NSCameraUsageDescription`/`NSPhotoLibraryUsageDescription`, AndroidManifest `CAMERA`)

## Blockers / Risks

- **Toolchain-forced version pins**: SDK 3.8.1 can't resolve the Riverpod 3.x / 4.x line (generators need analyzer ≥8.2 / SDK ≥3.9). Pinned to the stable 2.x line. `riverpod_lint`/`custom_lint` were dropped because they require `freezed_annotation ^2.2.0` in a way that conflicts; re-add only if the toolchain is bumped.
- Native Google Maps API key provisioning remains an external dependency (tracked in project memory).

## Decisions Made

- **Riverpod 2.x over 3.x/4.x**: forced by the installed Dart 3.8.1 toolchain; keeps `flutter pub get`/`analyze`/`test` green today. Revisit when Flutter/Dart is upgraded.
- **Session id sent as `X-Session-Id` header on `/ai/*` only**: matches the "attach automatically so feature code never passes it" rule in ARCHITECTURE.md. Backend field name to confirm against API_SPEC when feat-205 lands.
- **`StatefulShellRoute` for tabs**: each tab keeps its own navigation stack/state across switches; detail screens push full-screen on the root navigator (no bottom bar).

## Files Modified This Session

- `pubspec.yaml` — dependencies + description
- `lib/main.dart` — app entry (ProviderScope + router)
- `lib/core/**` — config, network, session, router, theme, widgets
- `lib/features/**/presentation/*.dart` — placeholder screens F1–F6 + HomeShell
- `test/widget_test.dart` — smoke test (boot + nav) and session-id persistence test
- `feature_list.json` — feat-001 → done with evidence

## Evidence of Completion

- [x] Analyze clean: `flutter analyze` → "No issues found!"
- [x] Tests pass: `flutter test` → "All tests passed!" (2 tests)
- [x] Full startup path: `./init.sh` runs pub get → analyze → test successfully

## Notes for Next Session

Run `./init.sh` first — it should be green immediately. Pick exactly one feature from `feature_list.json`; feat-201/203/204/205/206/207 are all unblocked. When starting a data-layer feature, add the retrofit API client + freezed DTOs under that feature's `data/` folder and run `dart run build_runner build --delete-conflicting-outputs`.
