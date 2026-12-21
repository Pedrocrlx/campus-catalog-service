"""Manage the connection to the existing Cosmos catalog container."""

from collections.abc import AsyncGenerator, Callable
from contextlib import AsyncExitStack, asynccontextmanager
from urllib.parse import urlsplit

from azure.core.credentials_async import AsyncTokenCredential
from azure.cosmos.aio import ContainerProxy, CosmosClient
from azure.identity.aio import ManagedIdentityCredential


@asynccontextmanager
async def connect_to_catalog(
    endpoint: str,
    environment: str,
    key: str | None = None,
) -> AsyncGenerator[ContainerProxy]:
    """Open a catalog container using the configured authentication mode.

    Args:
        endpoint: The Cosmos account or emulator URL.
        environment: The authentication mode, `dev` or `prod`.
        key: The emulator key used in `dev`.

    Yields:
        The container proxy for the existing Catalog data.

    Raises:
        ValueError: If the mode, endpoint, or emulator key is invalid.
    """
    if environment not in {"dev", "prod"}:
        raise ValueError("APP_ENV must be 'dev' or 'prod'.")
    if environment == "dev":
        if not key:
            raise ValueError("COSMOS_KEY is required in dev.")
        auth: str | Callable[[], AsyncTokenCredential] = key
    else:
        auth = ManagedIdentityCredential
    async with open_catalog(endpoint, auth) as container:
        yield container


@asynccontextmanager
async def open_catalog(
    endpoint: str, auth: str | Callable[[], AsyncTokenCredential]
) -> AsyncGenerator[ContainerProxy]:
    """Open the shared catalog container with a caller-provided credential.

    Args:
        endpoint: The Cosmos account or emulator URL.
        auth: Emulator key or Azure credential factory.

    Yields:
        The catalog container proxy.

    Raises:
        ValueError: If the endpoint is invalid or token authentication uses HTTP.
    """
    endpoint_parts = urlsplit(endpoint)
    if endpoint_parts.scheme not in {"http", "https"} or not endpoint_parts.hostname:
        raise ValueError("COSMOS_ENDPOINT must be an HTTP or HTTPS URL.")
    if not isinstance(auth, str) and endpoint_parts.scheme != "https":
        raise ValueError("COSMOS_ENDPOINT must use HTTPS outside dev.")
    async with AsyncExitStack() as stack:
        credential = (
            auth if isinstance(auth, str) else await stack.enter_async_context(auth())
        )
        client = CosmosClient(url=endpoint, credential=credential)
        # SDK startup performs I/O and can fail before __aenter__ returns.
        _ = stack.push_async_callback(client.close)
        _ = await client.__aenter__()
        database = client.get_database_client("campus-catalog")
        yield database.get_container_client("catalog-data")
