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

Set `APP_ENV=dev`, `COSMOS_ENDPOINT=http://cosmos:8081`, and the safe emulator
`COSMOS_KEY` from `.env.example` in your local `.env`. Then start FastAPI and
the local Cosmos DB NoSQL emulator:

```sh
docker compose up --build -d
docker compose logs -f catalog
```

- API: `http://localhost:8000/devices`
- API documentation: `http://localhost:8000/docs`
- Cosmos Data Explorer: `http://localhost:1234`
- Cosmos endpoint from the host: `http://localhost:8081`
- Cosmos readiness: `http://localhost:8080/ready`

The API queries the seeded emulator through its async Cosmos repository. To use
an Azure account instead, follow [the local Azure instructions](#development-and-azure-connections).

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
docker run --rm --env-file .env -p 127.0.0.1:8000:8000 campus-catalog-service
```

### Without Docker

Start the emulator with `docker compose up -d cosmos`. Create or update your local
`.env` yourself using `.env.example` as a reference. Then run:

```sh
uv run --locked --env-file .env uvicorn main:app --app-dir src --reload
```

For a standalone API container, use an endpoint reachable from that container;
`localhost` refers to the container itself. Compose handles this with service DNS.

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

The API reads these seeded documents through `/devices`. This import command
targets only the local emulator. Azure seeding will use a
separate write-capable identity and pre-provisioned resources; the API's runtime
identity will remain read-only.

### Development and Azure connections

`APP_ENV` selects authentication. Set it explicitly for the environment you want
to run. Set the endpoint separately. Changing the mode does not provision
infrastructure or copy emulator data.

| Variable | Local emulator | Local API with Azure Cosmos DB | API deployed in Azure |
| --- | --- | --- | --- |
| `APP_ENV` | `dev` | `azure-local` | `prod` |
| `COSMOS_ENDPOINT` | `http://localhost:8081` on host or `http://cosmos:8081` in Compose | Azure account HTTPS endpoint | Azure account HTTPS endpoint |
| `COSMOS_KEY` | Safe Base64 emulator placeholder from `.env.example` | Unused | Unused |

Create and update real environment files yourself. Copy the Azure account HTTPS
endpoint from the Cosmos DB account in the Azure portal. Configure deployed API
variables in Container Apps application settings or your deployment tooling.

The connection helper in `src/adapters/outbound/cosmos_connection.py` uses the
async Cosmos SDK. In `prod`, it obtains tokens using a system-assigned
`ManagedIdentityCredential`. The FastAPI lifespan keeps one client open per app
process and closes both the client and credential at shutdown or startup failure.
The repository performs queries and converts documents to domain models. Neither
component creates databases, containers, or seed data. Importing the application
does not open a database connection. Startup prepares the client; a successful
`GET /devices` is the connectivity and read-permission check.

To run the API on your computer against Azure Cosmos DB, grant your Azure
developer account the Cosmos DB data-plane **Cosmos DB Built-in Data Reader**
role and ensure your computer can reach the account endpoint. Set
`APP_ENV=azure-local` and `COSMOS_ENDPOINT` in your local `.env`, then run on
the host where Azure CLI is installed:

```sh
az login
uv run --locked --env-file .env uvicorn main:app --app-dir src --reload
```

Request `GET /devices` to check the connection and permissions. An empty array
is expected if the Azure container has no catalog documents. The local mode
uses the Azure CLI session available to the API process. The Catalog Docker
image does not include Azure CLI, so use the host command for this mode.

Before deploying the API to Azure:

1. Provision the Cosmos DB for NoSQL account, database `campus-catalog`, and
   container `catalog-data` with partition key `/id`.
2. Load representative data using a separate write-capable identity. Do not use
   the runtime service identity for seeding.
3. Enable a system-assigned managed identity on the Azure service hosting Catalog.
4. Assign that identity the Cosmos DB **data-plane** `Cosmos DB Built-in Data Reader`
   role scoped to the catalog container (including the required metadata access).
   An Azure resource-management Reader role alone does not grant data access.
5. Allow network access from Catalog to the Cosmos endpoint. Configure private
   networking/DNS if required by the deployment.
6. Set `APP_ENV=prod` and `COSMOS_ENDPOINT` on Catalog, then deploy the runtime image.
   Production requires HTTPS and never falls back to the emulator key.

`ManagedIdentityCredential` requires an Azure managed identity endpoint. Selecting
`prod` on an ordinary laptop does not provide an identity. For Azure E2E tests,
run Catalog on an Azure service with its managed identity; the HTTP test runner
can run elsewhere with network access to the API. Use a dedicated test Cosmos
account/container deployment and test data rather than customer production data.

References: [Python Cosmos authentication](https://learn.microsoft.com/en-us/azure/cosmos-db/how-to-python-get-started),
[Cosmos data-plane RBAC](https://learn.microsoft.com/en-us/azure/cosmos-db/nosql/how-to-connect-role-based-access-control),
and [vNext emulator authentication](https://learn.microsoft.com/en-us/azure/cosmos-db/emulator-linux#authentication).

### Manual end-to-end checks

For local development:

```sh
docker compose up --build -d
curl --fail http://localhost:8080/ready
curl --fail http://localhost:8000/devices
```

Wait for emulator readiness and API startup before requesting `/devices`. On an
unchanged freshly seeded volume, expect eight configurations, including the two
MacBook memory configurations. `/health` is liveness only; it does not prove
Cosmos connectivity. On Azure, request `/devices` from the deployed API and check
that it returns the provisioned test data. These manual checks do not run as part
of the unit suite or CI, and Azure provisioning is separate work.

### Public endpoint

Open `http://127.0.0.1:8000/devices` in your browser, or run:

```sh
curl http://127.0.0.1:8000/devices
```

This public endpoint returns catalog configurations from Cosmos DB as a JSON
array. No login is required. Availability belongs to the Loan service and is not included.

Follow the request through these files:

1. `src/main.py`: the HTTP endpoint calls `ListDevices.execute()`.
2. `src/application/use_cases/list_devices.py`: the use case calls `repository.list_all()`.
3. `src/application/ports/device_model_repository.py`: the port defines that repository method.
4. `src/adapters/outbound/cosmos_device_model_repository.py`: the adapter queries Cosmos and maps documents to `DeviceModel` objects.
5. FastAPI converts the returned objects into JSON for the response.
