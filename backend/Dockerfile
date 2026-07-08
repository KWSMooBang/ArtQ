# ArtQ backend image. Uses uv for fast, reproducible installs.
FROM python:3.12-slim AS base

# uv: copy the static binary from the official distroless image.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# Install dependencies first (cached layer) using only lockfiles.
COPY pyproject.toml uv.lock* ./
RUN uv sync --frozen --no-install-project --no-dev

# Copy the application and install the project itself.
COPY . .
RUN uv sync --frozen --no-dev

EXPOSE 8000

# Default entrypoint runs the web service. Batch jobs and migrations use the same
# image with a different command (see docs/DEPLOYMENT.md).
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
