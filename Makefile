# Run Ruff checks and manage the local Docker Compose environment.
.PHONY: lint lint-fix format format-check check test up down down-clean

lint:
	uv run --locked ruff check .

lint-fix:
	uv run --locked ruff check --fix .

format:
	uv run --locked ruff format .

format-check:
	uv run --locked ruff format --check .

check: lint format-check

test:
	uv run --locked pytest

up:
	docker compose up --build

down:
	docker compose down

# Delete local database volumes and remove orphan containers.
down-clean:
	docker compose down -v --remove-orphans
