# Manage local development, tests and Azure deployment.
.DEFAULT_GOAL := help
.PHONY: help lint lint-fix format format-check check test up down down-clean api-local requirements

help: ## Show available commands and their descriptions.
	@awk 'BEGIN { print "Usage: make <command>\n" } /^[a-zA-Z0-9_-]+:.*## / { split($$0, parts, "## "); split(parts[1], target, ":"); printf "  %-16s %s\n", target[1], parts[2] }' $(MAKEFILE_LIST)

lint: ## Check code for lint errors with Ruff.
	uv run --locked ruff check .

lint-fix: ## Apply automatic Ruff lint fixes.
	uv run --locked ruff check --fix .

format: ## Format Python files with Ruff.
	uv run --locked ruff format .

format-check: ## Check formatting without changing files.
	uv run --locked ruff format --check .

check: lint format-check ## Run lint and formatting checks.

test: ## Run the test suite with pytest.
	uv run --locked pytest

up: ## Start the Cosmos DB emulator; seed a fresh database volume.
	docker compose up -d

down: ## Stop and remove local containers, preserving database volumes.
	docker compose down

down-clean: ## Stop services and remove volumes and orphans; deletes local database data.
	docker compose down -v --remove-orphans

api-local: ## Start the Functions host with settings from .env.
	cd src && FUNCTIONS_WORKER_RUNTIME=python uv run --locked --env-file ../.env func start

requirements: ## Export locked dependencies for the Functions remote build.
	uv export --locked --no-dev --no-hashes --no-emit-project -o src/requirements.txt

.PHONY: infra-apply seed deploy smoke-test deploy-all nuke

infra-apply: ## Review and apply the Azure infrastructure changes.
	terraform -chdir=terraform init
	terraform -chdir=terraform validate
	terraform -chdir=terraform plan
	terraform -chdir=terraform apply

seed: ## Add missing models from seed.json using your Azure CLI identity.
	@endpoint=$$(terraform -chdir=terraform output -raw cosmos_endpoint) && \
		PYTHONPATH=src uv run --locked python -m scripts.seed_catalog "$$endpoint"

deploy: ## Publish the Python Function with a remote build.
	@app=$$(terraform -chdir=terraform output -raw function_name) && \
		cd src && uv run --locked func azure functionapp publish "$$app" --python --build remote

smoke-test: ## Check the public health endpoint and seeded device IDs.
	@url=$$(terraform -chdir=terraform output -raw devices_url) && \
		uv run --locked python -m scripts.smoke_test "$$url"

deploy-all: ## Apply infrastructure, seed, publish and check the catalog in order.
	$(MAKE) infra-apply
	$(MAKE) seed
	$(MAKE) deploy
	$(MAKE) smoke-test

nuke: ## Destroy all resources at once.
	terraform -chdir=terraform destroy
