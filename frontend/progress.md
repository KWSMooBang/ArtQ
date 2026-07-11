# Session Progress Log

## Current State

**Last Updated:** 2026-07-08
**Active Feature:** feat-201 — Event List Screen (DONE). feat-001 also DONE.

## Status

### What's Done

**feat-201 — EventListScreen (F1)** — full data/domain/presentation slice under `lib/features/events`:

- **data/**
  - `event_dtos.dart` — freezed + json_serializable DTOs matching backend `schemas.py` (`EventListItemDto`, `VenueSummaryDto`, `EventListResponseDto`); `@JsonKey` maps `start_date`/`end_date`/`page_size`/`has_next`
  - `events_api.dart` — retrofit `EventsApi.listEvents(type, region, status, page, pageSize)` → `GET /api/v1/events`
  - `events_repository.dart` — calls the API, unwraps `DioException.error` into `ApiException`
- **domain/**
  - `event_enums.dart` — `EventType`/`EventStatus` with `@JsonValue` wire mapping + Korean `label`/`wire` extensions
  - `event_filter.dart` — `EventFilter` value object (type/region/status)
- **presentation/**
  - `events_providers.dart` — `eventsApiProvider`/`eventsRepositoryProvider`, `eventFilterProvider` (Notifier), `eventListProvider` (AsyncNotifier: page-1 build that watches the filter, `loadMore()` appends, filter change reloads)
  - `event_list_screen.dart` — filters + infinite scroll (ScrollController prefetch ~400px) + pull-to-refresh (`RefreshIndicator` → `ref.refresh(eventListProvider.future)`); loading skeleton / empty (reset-filters) / error (retry) states; `EventCard` tap → `pushNamed(event-detail)`
  - `widgets/` — `EventCard`, `StatusBadge`, `EventCardSkeletonList`, `EventFilterBar`
- **init.sh** — now runs `dart run build_runner build` before analyze/test (generated `*.g.dart`/`*.freezed.dart` are git-ignored per root `.gitignore:44-45`, so they must be regenerated on each checkout). Guarded by a `grep build_runner pubspec.yaml` check.
- **analysis_options.yaml** — `invalid_annotation_target: ignore` (freezed `@JsonKey`-on-param workaround) + exclude generated files.

**feat-001 — Project Setup** — done in the prior session (scaffold, deps, feature-first structure, core network/router/theme/widgets, F1–F6 placeholders). See feature_list.json evidence.

### What's Next

1. feat-202 Event Detail & Booking Link (F2) — depends on feat-201 (now unblocked). EventDetailScreen is still a placeholder; wire `GET /events/{id}` + booking bottom sheet + `url_launcher`.
2. feat-203/204/205/206/207 remain open (all depend only on feat-001).
3. Native platform config still pending before feat-203/205 on-device (Maps keys, location/camera permission strings — ARCHITECTURE.md Platform Setup Checklist).

## Blockers / Risks

- **retrofit capped at `<4.8.0`**: `retrofit_generator 9.7.0` (newest the SDK 3.8.1 allows) can't parse retrofit 4.9's new `Parser.DartMappable` enum. Revisit when the Flutter/Dart toolchain is bumped (then `retrofit_generator 10.x` + retrofit 4.9 work).
- **Riverpod pinned to 2.x** (from feat-001): 3.x/4.x need SDK ≥3.9.
- End-to-end against a live backend not exercised here (requires Postgres/Redis + running API). Covered by widget/unit tests with a fake `EventsApi`.

## Decisions Made

- **DTOs used directly as the presentation model** (no separate hand-mapped domain entities), mirroring the backend's schema-as-model layering (router/service/repository/schemas). Keeps the first feature lean; revisit only if domain logic grows.
- **Generated code regenerated, not committed**: honors the pre-existing `.gitignore` for `*.g.dart`/`*.freezed.dart`; `init.sh` owns codegen so a fresh checkout is green.
- **`X-Session-Id` header only on `/ai/*`** (from feat-001) — unaffected here; events endpoints send no session id.

## Files Modified This Session

- `pubspec.yaml` — retrofit capped `<4.8.0`
- `analysis_options.yaml` — freezed workaround + exclude generated
- `init.sh` — build_runner step
- `lib/features/events/{data,domain,presentation}/**` — new
- `test/events_list_test.dart`, `test/support/fake_events_api.dart` — new
- `test/widget_test.dart` — boot test injects fake EventsApi (no real network), asserts AppBar title instead of old placeholder text
- `feature_list.json` — feat-201 → done

## Evidence of Completion

- [x] Clean-checkout sim: deleted all generated files, `./init.sh` regenerated them → green
- [x] Analyze clean: `flutter analyze` → "No issues found!"
- [x] Tests pass: `flutter test` → "All tests passed!" (8 tests)

## Notes for Next Session

`./init.sh` should be green immediately (it now runs codegen). For feat-202, reuse `eventsRepositoryProvider` pattern: add `getEvent(id)` to `EventsApi`/repository returning a detail DTO (`EventOut` shape: images[], booking_links[], venue full, source/source_url), then EventDetailScreen with image carousel, booking bottom sheet (multi-provider) + `url_launcher`, and the "Ask AI" entry passing `?eventId=` to the AI route (already wired in app_router).
