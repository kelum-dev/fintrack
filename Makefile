# Runs the tool versions locked in backend/uv.lock, and fails if that file is out of date.
.PHONY: up migrate test lint

up: .env
	docker compose up --build --detach --wait
	@echo "FinTrack is running: http://localhost:8000/api/docs"

migrate: .env
	docker compose up --detach --wait db
	cd backend && uv run --locked --env-file ../.env alembic upgrade head

test: .env
	docker compose up --detach --wait db
	uv run --project backend --locked pytest scripts/tests
	cd backend && uv run --locked --env-file ../.env pytest

lint:
	uv run --project backend --locked ruff check .
	uv run --project backend --locked ruff format --check .
	cd backend && uv run --locked mypy

# Has no prerequisites, so make runs this only when .env is missing.
.env:
	cp .env.example .env
