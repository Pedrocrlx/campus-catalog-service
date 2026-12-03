"""Manage the connection to the existing Cosmos catalog container."""

from collections.abc import AsyncGenerator
from contextlib import AsyncExitStack, asynccontextmanager
from urllib.parse import urlsplit

from azure.cosmos.aio import ContainerProxy, CosmosClient
from azure.identity.aio import ManagedIdentityCredential


@asynccontextmanager
async def connect_to_catalog(
    endpoint: str,
    environment: str,
    key: str | None = None,
) -> AsyncGenerator[ContainerProxy]:
    """Use an emulator key in dev or system-assigned managed identity in prod."""
    if environment not in {"dev", "prod"}:
        raise ValueError("APP_ENV must be 'dev' or 'prod'.")
    endpoint_parts = urlsplit(endpoint)
    if endpoint_parts.scheme not in {"http", "https"} or not endpoint_parts.hostname:
        raise ValueError("COSMOS_ENDPOINT must be an HTTP or HTTPS URL.")
    if environment == "prod" and endpoint_parts.scheme != "https":
        raise ValueError("COSMOS_ENDPOINT must use HTTPS in prod.")
    async with AsyncExitStack() as stack:
        if environment == "prod":
            credential = await stack.enter_async_context(ManagedIdentityCredential())
        else:
            if not key:
                raise ValueError("COSMOS_KEY is required in dev.")
            credential = key
        client = CosmosClient(url=endpoint, credential=credential)
        # SDK startup performs I/O and can fail before __aenter__ returns.
        _ = stack.push_async_callback(client.close)
        _ = await client.__aenter__()
        database = client.get_database_client("campus-catalog")
        yield database.get_container_client("catalog-data")
