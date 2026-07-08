# ArtQ Frontend

Flutter app for ArtQ: browse exhibitions/performances, explore them on a map, read curated collections, ask AI about artworks, and see the daily "Today's Pick" popup.

See the project-wide overview at [../README.md](../README.md).

## Tech Stack

- Flutter (Dart 3.x)
- Riverpod (state management), go_router (routing)
- dio + retrofit, freezed + json_serializable (networking/models)
- google_maps_flutter + geolocator (map)
- image_picker (camera/gallery for AI photo description)
- Release pipeline: [Codemagic](https://codemagic.io/) — see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)

## Documentation

- [docs/PRODUCT.md](docs/PRODUCT.md) — product requirements, feature-to-screen mapping
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — app architecture, folder structure
- [docs/SCREENS.md](docs/SCREENS.md) — per-screen specification
- [docs/API_INTEGRATION.md](docs/API_INTEGRATION.md) — screen-to-endpoint mapping, error/retry rules
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — Codemagic release pipeline, code signing, store distribution

## Getting Started

```bash
./init.sh
```

`init.sh` installs dependencies (`flutter pub get`), analyzes (`flutter analyze`), and runs tests (`flutter test`) once `pubspec.yaml` exists. Until then, it reports that `feat-001` (Project Setup) is still pending.

Once scaffolded, run the app with:

```bash
flutter run
```

## Project Status

Feature backlog and status live in [feature_list.json](feature_list.json). See [AGENTS.md](AGENTS.md) for the full agent-assisted development workflow (startup steps, definition of done, session handoff).
