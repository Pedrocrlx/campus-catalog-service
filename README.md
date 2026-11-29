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

## Run locally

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
