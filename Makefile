# Runs the tool versions locked in backend/uv.lock, and fails if that file is out of date.
.PHONY: test lint

test:
	uv run --project backend --locked pytest scripts/tests
	cd backend && uv run --locked pytest

lint:
	uv run --project backend --locked ruff check .
	uv run --project backend --locked ruff format --check .
	cd backend && uv run --locked mypy
