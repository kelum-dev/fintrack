# For local development. The small, hardened production image comes later.
FROM python:3.13.18-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.14 /uv /bin/

# Packages live outside /app, and Python writes no cache files into the source folder.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Packages change less often than code, so installing them first lets Docker reuse this step.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

COPY app ./app
COPY migrations ./migrations

CMD ["fastapi", "dev", "--host", "0.0.0.0"]
