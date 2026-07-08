# ArtQ Frontend Deployment (Codemagic)

Related docs: [ARCHITECTURE.md](ARCHITECTURE.md) · backend [DEPLOYMENT.md](../../backend/docs/DEPLOYMENT.md)

## Confirmed Decision

CI/CD and release pipeline: **Codemagic**. It owns building, code signing, and uploading to both stores, so the app repo doesn't need to carry signing secrets or Fastlane scripts directly.

## Environments / Flavors

| Flavor | API base URL | Distribution |
|---|---|---|
| `dev` | dev backend | Internal only (Codemagic build artifact / ad-hoc) |
| `staging` | staging backend, if one exists (see backend [DEPLOYMENT.md](../../backend/docs/DEPLOYMENT.md) open items) | TestFlight internal group / Play Internal testing track |
| `prod` | prod backend | TestFlight external / Play production track |

- Flavors are implemented with Flutter's `--dart-define=API_BASE_URL=...` (and any other per-environment values) rather than separate Flutter "flavors" infrastructure, unless platform-specific bundle IDs per environment become necessary later
- Codemagic workflows map 1:1 to flavors, each passing its own `--dart-define` values as build arguments

## Code Signing

- **iOS**: Codemagic's automatic code signing, using an App Store Connect API key (generated in Apple Developer, uploaded once to Codemagic). Codemagic manages certificates/provisioning profiles — none are committed to the repo
- **Android**: upload keystore stored as an encrypted Codemagic environment variable group, referenced by the workflow. Not committed to the repo
- Both platforms' secrets live only in Codemagic's environment variable groups, scoped per workflow (dev/staging/prod use separate groups so a dev build can never accidentally sign with prod credentials)

## Versioning

- `pubspec.yaml` `version: X.Y.Z+build` — `X.Y.Z` bumped manually per release, `+build` set automatically by Codemagic to `$PROJECT_BUILD_NUMBER` (monotonically increasing) so store uploads never collide on build number

## Workflows (proposed)

| Trigger | Workflow | Output |
|---|---|---|
| Push to feature branch / PR | `flutter analyze` + `flutter test` only, no build artifact | CI status check |
| Push to `main` | build `staging` flavor | TestFlight internal group + Play Internal testing track |
| Git tag `v*` | build `prod` flavor | TestFlight external / Play production track (manual release/rollout, not auto-published to end users) |

- Store listing metadata (screenshots, descriptions) is managed directly in App Store Connect / Play Console, not automated in v1

## Required Setup (before first release build)

- Apple Developer Program membership + bundle ID registered
- Google Play Console developer account + app entry created
- App Store Connect API key uploaded to Codemagic
- Android upload keystore generated and uploaded to Codemagic
- Google Maps API keys issued per platform and restricted (see [ARCHITECTURE.md](ARCHITECTURE.md) platform setup checklist)

## Open Items to Confirm Before Implementation

- Whether a `staging` backend environment actually exists by the time this is needed (tracked as an open item in backend DEPLOYMENT.md)
- App name / bundle ID / package name finalization
- Whether both platforms ship simultaneously for v1, or one platform first
