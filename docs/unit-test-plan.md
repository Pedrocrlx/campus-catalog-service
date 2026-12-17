# Catalog unit test plan

Run the unit suite with `make test` (`uv run --locked pytest`). Use small in-memory fakes and synthetic data so the suite can run in CI without Docker, Azure credentials, or network access.

## Unit tests

1. **`ListDevices`**. In `tests/test_list_devices.py`, arrange an in-memory repository whose `list_all()` returns two `DeviceModel` instances with the same brand and model name but different IDs and specifications. Inject it into `ListDevices`, await `execute()`, and assert that the result contains both complete models. This verifies that the use case preserves distinct catalog configurations without connecting to Cosmos DB.
2. **Cosmos document mapping**. Use a fake container that yields documents asynchronously. Check that the adapter converts string IDs to UUIDs and preserves specifications with different fields across categories. Cover an empty result and verify that a read failure propagates instead of appearing as an empty catalog.
3. **Cosmos connection**. Substitute the SDK client and credential. Check that `dev` requires and uses a key, `prod` requires HTTPS and uses managed identity, and invalid environments or endpoints are rejected. Verify cleanup on shutdown and when client startup fails.

## HTTP and integration tests

- **HTTP contract**. Invoke Azure Functions handlers with a fake Cosmos container and no Cosmos connection. Check that `GET /health` returns `200` with `{"status": "ok"}` and that unauthenticated `GET /devices` returns `200` with the expected JSON fields, including `[]` for an empty catalog. The catalog payload should contain only device-model metadata. Physical units and availability belong to Loan.
- **Cosmos integration**. Automate a read against seeded data in the emulator or a dedicated Azure test environment to verify real queries and document compatibility. Verify managed identity permissions in Azure.
- **Future catalog rules**. Add cases for brand, model, and category searches once their behavior is defined. Cover matching and no results, then test any specified input validation or filter combinations at the layer that implements them.

## Course alignment and CI

- The persistence lecture demonstrates injecting a repository through its port so the use case can run with a fake. [Week 4, slides 9–10](https://drive.google.com/file/d/1II-RCtIK1y--b_nRs8hY6EyDdrfY766U/view)
- The assessment expects automated unit and integration tests, effective use of fakes, and visible CI results. Its concurrency and idempotency criteria apply at system level. Cover concurrent reservations and retry-safe state changes in the services that own those operations. [Assessment specification and marking rubric](https://drive.google.com/file/d/1NZaQbjqlBUWEhajibpZxsxs4xorimN21/view)
- The [current CI workflow](../.github/workflows/ci.yaml) runs `make test` before packaging the Function for remote build. Add a visible integration test run and report Python coverage. Session 11 uses 80% as the lab's coverage gate and expects test failures to block deployment. The current workflow has no coverage gate or deployment job. [Session 11, slides 183–186](https://drive.google.com/file/d/1OQRQS9zQyXSg7MjXZ0E6D-Gmn5TJxdTZ/view)
