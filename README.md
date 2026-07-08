# ArtQ

A culture/art curator app that lets users browse ongoing exhibitions and performances in real time, discover nearby events on a map, and go deeper through AI curation and Q&A.

## Repository Structure

```
ArtQ/
  backend/    # FastAPI service (API, data sync, AI, batch jobs)
  frontend/   # Flutter app (iOS/Android)
```

Each side is a self-contained project with its own agent harness (`AGENTS.md`, `feature_list.json`, `init.sh`) and documentation (`docs/`).

## Core Features

1. List of ongoing exhibitions/performances
2. Detail view + booking link
3. Map-based nearby/viewport exploration
4. Curation content
5. AI Q&A + artwork photo description
6. "Today's Pick" (artwork/artist/performance) popup

## Tech Stack

| | |
|---|---|
| Backend | FastAPI, PostgreSQL + PostGIS, Redis, `uv` |
| Frontend | Flutter, Riverpod, go_router, Google Maps |
| Exhibition/performance data | Public/external API integration (KOPIS, Culture Portal, etc.) |
| Booking | Deep-link to external ticketing providers (no in-house payment) |
| AI (Q&A / image description) | Provider TBD — backend exposes a swappable `AIProvider` interface |
| Backend deployment | AWS: ECS Fargate, RDS (PostgreSQL/PostGIS), ElastiCache (Redis), Terraform, GitHub Actions |
| Frontend release pipeline | Codemagic (code signing, TestFlight/Play Console distribution) |

## Documentation

- Backend: [backend/docs/PRODUCT.md](backend/docs/PRODUCT.md) · [backend/docs/ARCHITECTURE.md](backend/docs/ARCHITECTURE.md) · [backend/docs/DATA_MODEL.md](backend/docs/DATA_MODEL.md) · [backend/docs/API_SPEC.md](backend/docs/API_SPEC.md) · [backend/docs/EXTERNAL_INTEGRATIONS.md](backend/docs/EXTERNAL_INTEGRATIONS.md) · [backend/docs/DEPLOYMENT.md](backend/docs/DEPLOYMENT.md)
- Frontend: [frontend/docs/PRODUCT.md](frontend/docs/PRODUCT.md) · [frontend/docs/ARCHITECTURE.md](frontend/docs/ARCHITECTURE.md) · [frontend/docs/SCREENS.md](frontend/docs/SCREENS.md) · [frontend/docs/API_INTEGRATION.md](frontend/docs/API_INTEGRATION.md) · [frontend/docs/DEPLOYMENT.md](frontend/docs/DEPLOYMENT.md)

## Getting Started

Each project tracks its own feature backlog in `feature_list.json` and verifies its environment via `init.sh`.

```bash
# Backend
cd backend
./init.sh   # installs deps (uv), lints, runs tests once feat-001 has scaffolded pyproject.toml

# Frontend
cd frontend
./init.sh   # installs deps (flutter pub get), analyzes, runs tests once feat-001 has scaffolded pubspec.yaml
```

See `backend/AGENTS.md` and `frontend/AGENTS.md` for the full agent-assisted development workflow (startup steps, definition of done, session handoff).

## Current Status

Both projects are at the documentation/planning stage — `feat-001` (Project Setup) has not been scaffolded yet in either. See each `feature_list.json` for the full backlog.
