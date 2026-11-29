# campus-catalog-service

Catalog Service for the Campus IT Loan System.

## Documentation

- [MVP Definition](docs/mvp-definition.md): project scope and architecture, exported from Notion on 29 November 2026. Notion remains the source of truth; this Markdown file is a snapshot.
- [Catalog data model](docs/data-model.md): Mermaid diagram, field meanings, and separate equipment configurations.

## Development setup

Install Python 3.14 or newer and uv, then run:

```sh
uv sync
```

This installs `fastapi[standard]`, including the FastAPI CLI and Uvicorn, into the
local `.venv` using `uv.lock`.

## Linting and formatting

Ruff is installed as a development dependency by `uv sync`. Its configuration in
`pyproject.toml` checks common errors, unused imports, import ordering, and module
docstrings, and formats code with an 88-character line-length target.

Check the code without changing files:

```sh
uv run ruff check .
uv run ruff format --check .
```

Apply automatic lint fixes and formatting:

```sh
uv run ruff check --fix .
uv run ruff format .
```

Makefile shortcuts: `make lint`, `make lint-fix`, `make format`, and
`make format-check`. Run `make check` for both lint and formatting checks.

## Tests and CI

Install development dependencies with `uv sync`, then run:

```sh
make test
# Equivalent: uv run --locked pytest
```

Pytest discovers tests under `tests/` and adds `src/` to the import path through
`pyproject.toml`. `tests/test_health.py` is a simple pytest example that calls
the public health endpoint and checks its response. Pytest also runs the existing
unittest-based device-listing tests. These tests do not require Docker or Cosmos DB.

The [CI workflow](.github/workflows/ci.yaml) runs on pushes to `main` and pull
requests targeting `main` or `dev`. It checks Ruff linting and formatting, runs
pytest, then builds the Docker runtime image only after all checks pass.
The workflow does not push an image or deploy the service.

## Run locally

### Docker Compose

Start FastAPI and the local Cosmos DB NoSQL emulator:

```sh
docker compose up --build -d
docker compose logs -f catalog
```

- API: `http://localhost:8000/devices`
- API documentation: `http://localhost:8000/docs`
- Cosmos Data Explorer: `http://localhost:1234`
- Cosmos endpoint from the host: `http://localhost:8081`
- Cosmos readiness: `http://localhost:8080/ready`

The API still returns sample data from its in-memory adapter. The emulator runs
alongside it but is not connected to the repository yet. A future Cosmos adapter
will use `http://cosmos:8081` from inside the Compose network.

The [Cosmos DB emulator](https://learn.microsoft.com/en-us/azure/cosmos-db/emulator-linux)
supports the NoSQL API used in production. SQLite is relational and would require
a different adapter and query implementation. The emulator uses HTTP locally and
does not enforce authentication; published ports are bound to localhost.
Production uses Azure Cosmos DB with HTTPS and managed identity.

Source changes reload automatically through the Compose bind mount. Rebuild after
dependency changes. Emulator data persists in the `cosmos-data` volume when you
run `docker compose down`. The Data Explorer can take a little time to start.

The Dockerfile's `build` stage installs locked runtime dependencies. Its `runtime`
stage runs as a non-root user with application code and the resulting virtual
environment. It runs without reload outside Compose:

```sh
docker build --target runtime -t campus-catalog-service .
docker run --rm -p 127.0.0.1:8000:8000 campus-catalog-service
```

### Without Docker

```sh
uv run uvicorn main:app --app-dir src --reload
```

The development server listens on `http://127.0.0.1:8000`. Test the public health
check from another terminal:

```sh
curl http://127.0.0.1:8000/health
```

Expected response: `{"status":"ok"}` with HTTP 200. This checks that the API is
running; it does not check database readiness or external dependencies.
Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

## Browse the catalog

### Sample seed data

[`seed.json`](seed.json) contains eight illustrative catalog configurations:
laptops, cameras, tablets, and headphones. These are demonstration records, not
verified campus inventory. Each configuration has a stable UUID, including
separate IDs for the 16 GB and 32 GB laptop configurations. Existing sample model
IDs are preserved. The file contains a plain JSON array suitable for a seed loader;
physical units and availability belong to the Loan Service.

Start the local environment:

```sh
make up
```

On a fresh data volume, the emulator runs
[`01-seed-catalog.csh`](scripts/cosmos-init/01-seed-catalog.csh) automatically.
This Cosmos DB Shell script creates the `campus-catalog` database and
`catalog-data` container with partition key `/id`, then imports `seed.json`.
Compose mounts the script at `/init` and enables `ENABLE_INIT_DATA`.

Existing data volumes skip startup initialization. Restarting containers does not
reload edits to `seed.json`. To initialize from scratch, run `make down-clean`
and then `make up`. **This deletes all data in the local Compose volumes.**
To import updated sample records into an existing initialized container without
resetting the volume, run:

```sh
docker compose exec -T cosmos cosmoshell.sh -c 'import /seed/seed.json --database=campus-catalog --container=catalog-data --mode=upsert'
```

That import replaces matching IDs and leaves other records intact. No Python
seeding script or Cosmos SDK installation is needed.

The API still uses its in-memory adapter, so seeding does not change `/devices`
yet. This command targets only the local emulator. Azure seeding will use a
separate write-capable identity and pre-provisioned resources; the API's runtime
identity will remain read-only.

### Public endpoint

Open `http://127.0.0.1:8000/devices` in your browser, or run:

```sh
curl http://127.0.0.1:8000/devices
```

This public endpoint returns two sample device models as a JSON array. No login
is required. The data is held in memory for local exploration; Cosmos DB is not
connected yet. Availability belongs to the Loan service and is not included.

Follow the request through these files:

1. `src/main.py`: the HTTP endpoint calls `ListDevices.execute()`.
2. `src/application/use_cases/list_devices.py`: the use case calls `repository.list_all()`.
3. `src/application/ports/device_model_repository.py`: the port defines that repository method.
4. `src/adapters/in_memory_device_model_repository.py`: the adapter supplies sample `DeviceModel` objects.
5. FastAPI converts the returned objects into JSON for the response.
