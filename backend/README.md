# ArtQ Backend

FastAPI service powering the ArtQ culture/art curator app: exhibition/performance data sync, list/detail/geo-search APIs, curation, AI Q&A, and the daily "Today's Pick".

See the project-wide overview at [../README.md](../README.md).

## Tech Stack

- FastAPI (Python 3.12+), SQLAlchemy 2.0 (async) + Alembic
- PostgreSQL + PostGIS, Redis
- APScheduler for batch jobs (external data sync, daily pick)
- Package manager: [uv](https://github.com/astral-sh/uv)
- Deployment target: AWS (ECS Fargate, RDS, ElastiCache, Terraform, GitHub Actions) — see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)

## Documentation

- [docs/PRODUCT.md](docs/PRODUCT.md) — product requirements
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — system architecture, directory layout, core flows
- [docs/DATA_MODEL.md](docs/DATA_MODEL.md) — database schema
- [docs/API_SPEC.md](docs/API_SPEC.md) — endpoint plan
- [docs/EXTERNAL_INTEGRATIONS.md](docs/EXTERNAL_INTEGRATIONS.md) — KOPIS / Culture Portal integration design
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — AWS deployment (ECS Fargate, RDS, ElastiCache, Terraform, CI/CD)

## Getting Started

```bash
./init.sh
```

`init.sh` installs dependencies (`uv sync`), lints (`uv run ruff check .`), and runs tests (`uv run pytest`) once `pyproject.toml` exists. Until then, it reports that `feat-001` (Project Setup) is still pending.

Once scaffolded, run the dev server with:

```bash
uv run uvicorn app.main:app --reload
```

## Project Status

Feature backlog and status live in [feature_list.json](feature_list.json). See [AGENTS.md](AGENTS.md) for the full agent-assisted development workflow (startup steps, definition of done, session handoff).
