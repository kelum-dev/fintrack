# Runs the tool versions locked in backend/uv.lock and frontend/package-lock.json, and fails if
# either file is out of date.
.PHONY: up migrate test lint api-types frontend/openapi.json

# npm writes this file when it finishes installing.
FRONTEND_PACKAGES = frontend/node_modules/.package-lock.json

up: .env
	docker compose up --build --detach --wait
	@echo "FinTrack is running: http://localhost:8000/api/docs"

migrate: .env
	docker compose up --detach --wait db
	cd backend && uv run --locked --env-file ../.env alembic upgrade head

test: .env $(FRONTEND_PACKAGES)
	docker compose up --detach --wait db
	uv run --project backend --locked pytest scripts/tests
	cd backend && uv run --locked --env-file ../.env coverage run -m pytest
	cd backend && uv run --locked coverage report
	@echo "Service code only, which must stay at 70% or more:"
	cd backend && uv run --locked coverage report --include="app/*/service.py" --fail-under=70
	cd frontend && npm run --silent test

lint: $(FRONTEND_PACKAGES) frontend/openapi.json
	uv run --project backend --locked ruff check .
	uv run --project backend --locked ruff format --check .
	cd backend && uv run --locked mypy
	cd frontend && npm run --silent lint
	@cd frontend && npm run --silent check-api || \
		{ echo "The frontend's types don't match the API. Run: make api-types"; exit 1; }

# Run this after changing what the API sends or accepts.
api-types: $(FRONTEND_PACKAGES) frontend/openapi.json
	cd frontend && npm run --silent generate-api

# The API's description of itself. The API needs settings to start, but not a database, so the
# example settings are enough.
frontend/openapi.json:
	cd backend && uv run --locked --env-file ../.env.example python -c \
		"import json; from app.main import app; print(json.dumps(app.openapi()))" > ../$@

$(FRONTEND_PACKAGES): frontend/package.json frontend/package-lock.json
	cd frontend && npm ci
	@touch $@

# Has no prerequisites, so make runs this only when .env is missing.
.env:
	cp .env.example .env
