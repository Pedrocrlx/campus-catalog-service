# campus-catalog-service

Catalog Service for the Campus IT Loan System.

## Documentation

- [MVP Definition](docs/mvp-definition.md): project scope and architecture, exported from Notion on 29 November 2026. Notion remains the source of truth; this Markdown file is a snapshot.
- [Catalog data model](docs/data-model.md): Mermaid diagram, field meanings, and separate equipment configurations.
- [Hosting decision and C4 views](docs/adr-001-catalog-functions.md). The repository MVP includes the approved December hosting change.

## Run locally

Install uv, Azure Functions Core Tools v4 (the `func` command), and Docker Compose.
The Function root is `src/`. Use Python 3.14 for both local and remote builds.
From the repository root run

```sh
uv sync --locked
cp -n .env.example .env
make up
curl --fail --retry 40 --retry-all-errors --retry-delay 1 http://localhost:8080/ready
make api-local
```

If you already have a Docker-era .env, change COSMOS_ENDPOINT to
http://localhost:8081 and check APP_ENV=dev and COSMOS_KEY against .env.example.
Compose starts only the Cosmos DB for NoSQL emulator. Wait for
readiness and the initial import before testing from another terminal.
The Functions host may log a storage health warning because local host storage
is unset. The HTTP routes work without it.

```sh
curl -fsS http://localhost:7071/health
curl -fsS http://localhost:7071/devices
```

Both routes are anonymous and GET-only. Health checks liveness. Devices returns
a JSON array with eight configurations on a freshly seeded volume, or [] for an
empty catalog. IDs match seed.json. Loan owns availability. Cosmos service
failures return 503 and invalid configuration or malformed documents return 500.
Stop the host with Ctrl+C and run `make down`. The Cosmos volume persists.
`make down-clean` deletes local volumes and their data.

Use `APP_ENV=dev` for the local emulator. `make api-local` starts the local
Functions host. If port 7071 is busy, check `ss -ltnp sport = :7071` on Linux
and stop the previous host with Ctrl+C in its terminal before restarting.
In Azure, `APP_ENV=prod` uses managed identity over HTTPS. Only the separate
Azure seed script uses Azure CLI credentials for Cosmos access.

## Verification and packaging

Run `make check test`. After changing dependencies, run `uv lock` and
`make requirements` and commit both lock and export. CI checks the export,
indexes the triggers, runs tests and uploads a source ZIP for remote build.
CI does not deploy.

## Azure deployment

Install Terraform, Azure CLI and Azure Functions Core Tools v4. Use Python 3.14
and uv. Run the commands from the repository root.

### First deployment

Sign in and select the subscription that holds the catalog. Use the existing
Terraform state if the resources already exist. Keep state files private
because they contain storage credentials.

```sh
az login
az account set --subscription "<subscription-id>"
az ad signed-in-user show --query id -o tsv
cp -n terraform/terraform.tfvars.example terraform/terraform.tfvars
```

Set `subscription_id` and `cloud_location` in `terraform/terraform.tfvars`.
Use the user object ID printed above for `seed_principal_id`. Keep this file
local. Choose a region that supports Flex Consumption and Cosmos DB serverless.
For a new deployment, choose an available `cosmos_account_name` if the default
is already taken. Keep the existing account name for an existing deployment.

Run `make deploy-all`. Review the Terraform plan before typing `yes`. Check that it keeps the existing
Cosmos database and container. The command stops if any step fails.

| Step | Command | What it does |
| --- | --- | --- |
| 1 | `make infra-apply` | Initializes and validates Terraform, shows the plan and applies approved changes. |
| 2 | `make seed` | Adds missing models from `seed.json` to `campus-catalog/catalog-data`. |
| 3 | `make deploy` | Publishes the Function from `src/` with a remote Python build. |
| 4 | `make smoke-test` | Checks `/health` and verifies that `/devices` returns every seed ID. |

If you already applied the infrastructure before the seed command was added,
run `make infra-apply` once to save the new `cosmos_endpoint` output. The other
commands read their targets from Terraform state.

### Seed permissions and retries

Terraform grants the Cosmos DB Built-in Data Contributor role to
`seed_principal_id` and the Built-in Data Reader role to the Function's managed
identity. Both grants apply only to the catalog container. The seed script
uses your Azure CLI login.

If step 2 returns 403, check that your signed-in user matches
`seed_principal_id` and allow time for the role assignment to take effect.
Resume with `make seed`, `make deploy` and `make smoke-test`.

You can safely repeat the seed after a partial import. It skips existing IDs
and leaves other documents untouched. Editing an existing model in `seed.json`
will not update that model in Azure.

### Later deployments

For code changes, run `make deploy` followed by `make smoke-test`. For new
models, run `make seed` followed by `make smoke-test`. The smoke test retries
for about 90 seconds while the Function starts. To print the public URL, run
`terraform -chdir=terraform output -raw devices_url`.

### Check Application Insights

Terraform connects the Function App to `catalog-test-appinsights`. Run
`make smoke-test` to generate requests. In the Azure portal, open that
Application Insights resource and select **Logs**. Allow a few minutes for
requests to appear, then run this query to check the latest invocations.

```kusto
requests
| where timestamp > ago(30m)
| project timestamp, name, resultCode, success, duration
| order by timestamp desc
| take 20
```

### Catalog queries

`GET /devices` lists public device configurations. Optional `brand` and
`category` parameters match the complete value case-insensitively; `model`
performs a case-insensitive substring search. Multiple parameters are combined
with AND. For example, `/devices?brand=Apple&model=MacBook&category=Laptop`.
No matches return an empty array. `GET /devices/{id}` returns one configuration
by UUID, or 400 for a malformed UUID and 404 when it does not exist.

### Cosmos integration test

The integration test creates and deletes a uniquely named container in a
**dedicated existing test database**. Configure `CATALOG_TEST_COSMOS_ENDPOINT`
with the test account or emulator URL, `CATALOG_TEST_COSMOS_DATABASE` with the
existing test database name, and `CATALOG_TEST_COSMOS_KEY` with its key in the
shell or a secure test runner. Obtain the endpoint and key from your test Cosmos
account or emulator; do not use production credentials. The account needs
permission to create and delete containers and write test documents. Run
`uv run --locked pytest tests/test_cosmos_integration.py -v`. The test skips
when configuration is absent.
