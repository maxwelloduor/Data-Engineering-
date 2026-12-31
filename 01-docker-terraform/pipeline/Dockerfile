FROM python:3.13.10-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/

WORKDIR /app

ENV PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./
COPY pipeline/pyproject.toml pipeline/pyproject.toml
RUN uv sync --locked --project pipeline --no-install-project --no-dev

COPY pipeline/ingest_data.py pipeline/ingest_data.py