"""Verify Cosmos connection configuration and cleanup with SDK doubles."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, Mock

import pytest
from azure.cosmos.aio import ContainerProxy, CosmosClient, DatabaseProxy
from azure.cosmos.exceptions import CosmosHttpResponseError
from azure.identity.aio import AzureCliCredential, ManagedIdentityCredential

from adapters.outbound import cosmos_connection

PRODUCTION_ENDPOINT = "https://catalog.example"
DEVELOPMENT_ENDPOINT = "http://localhost:8081"


class CosmosSDKDoubles:
    """Provide explicit mocks for the SDK calls the adapter makes."""

    def __init__(self) -> None:
        """Build the client, database, container, and credential doubles."""
        self.container: Mock = Mock(spec=ContainerProxy)
        self.get_container_client: Mock = Mock(return_value=self.container)
        database = Mock(
            spec=DatabaseProxy, get_container_client=self.get_container_client
        )
        self.get_database_client: Mock = Mock(return_value=database)
        self.client_enter: AsyncMock = AsyncMock()
        self.client_close: AsyncMock = AsyncMock(return_value=None)
        connection = MagicMock(
            spec=CosmosClient,
            __aenter__=self.client_enter,
            close=self.client_close,
            get_database_client=self.get_database_client,
        )
        self.client: Mock = Mock(spec=CosmosClient, return_value=connection)

        self.identity_exit: AsyncMock = AsyncMock(return_value=None)
        self.credential: MagicMock = MagicMock(
            spec=ManagedIdentityCredential,
            __aexit__=self.identity_exit,
        )
        self.identity_enter: AsyncMock = AsyncMock(return_value=self.credential)
        self.credential.__aenter__ = self.identity_enter
        self.managed_identity: Mock = Mock(
            spec=ManagedIdentityCredential,
            return_value=self.credential,
        )
        self.cli: Mock = Mock(spec=AzureCliCredential)


@pytest.fixture
def sdk(monkeypatch: pytest.MonkeyPatch) -> CosmosSDKDoubles:
    """Replace the SDK constructors used by the connection adapter.

    Args:
        monkeypatch: The fixture that restores SDK constructors after each test.

    Returns:
        The Azure SDK doubles used by the adapter.
    """
    doubles = CosmosSDKDoubles()
    monkeypatch.setattr(cosmos_connection, "CosmosClient", doubles.client)
    monkeypatch.setattr(
        cosmos_connection, "ManagedIdentityCredential", doubles.managed_identity
    )
    monkeypatch.setattr(cosmos_connection, "AzureCliCredential", doubles.cli)
    return doubles


def test_development_connects_with_the_emulator_key(
    sdk: CosmosSDKDoubles,
) -> None:
    """Verify that development uses the supplied key over an HTTP endpoint.

    Args:
        sdk: The Azure SDK doubles installed by the fixture.
    """

    async def connect() -> None:
        """Check that the connection yields the existing catalog container."""
        async with cosmos_connection.connect_to_catalog(
            endpoint=DEVELOPMENT_ENDPOINT, environment="dev", key="test-emulator-key"
        ) as container:
            assert container is sdk.container
            sdk.client_enter.assert_awaited_once()

    asyncio.run(connect())

    sdk.client.assert_called_once_with(
        url=DEVELOPMENT_ENDPOINT, credential="test-emulator-key"
    )
    sdk.managed_identity.assert_not_called()
    sdk.cli.assert_not_called()
    sdk.get_database_client.assert_called_once_with("campus-catalog")
    sdk.get_container_client.assert_called_once_with("catalog-data")
    sdk.client_close.assert_awaited_once()


def test_production_uses_managed_identity_and_closes_resources_on_shutdown(
    sdk: CosmosSDKDoubles,
) -> None:
    """Verify that production uses HTTPS and releases both SDK resources.

    Args:
        sdk: The Azure SDK doubles installed by the fixture.
    """

    async def connect() -> None:
        """Check that the client and credential stay open inside the context."""
        async with cosmos_connection.connect_to_catalog(
            endpoint=PRODUCTION_ENDPOINT, environment="prod"
        ):
            sdk.client_close.assert_not_awaited()
            sdk.identity_exit.assert_not_awaited()

    asyncio.run(connect())

    sdk.client.assert_called_once_with(
        url=PRODUCTION_ENDPOINT, credential=sdk.credential
    )
    sdk.managed_identity.assert_called_once_with()
    sdk.cli.assert_not_called()
    sdk.identity_enter.assert_awaited_once()
    sdk.client_enter.assert_awaited_once()
    sdk.client_close.assert_awaited_once()
    sdk.identity_exit.assert_awaited_once()


@pytest.mark.parametrize(
    ("endpoint", "environment", "key", "message"),
    [
        pytest.param(
            PRODUCTION_ENDPOINT, "staging", None, "APP_ENV must be", id="unknown-mode"
        ),
        pytest.param(
            "catalog.example", "prod", None, "COSMOS_ENDPOINT", id="missing-scheme"
        ),
        pytest.param("https://", "prod", None, "COSMOS_ENDPOINT", id="missing-host"),
        pytest.param(
            "ftp://catalog.example",
            "prod",
            None,
            "COSMOS_ENDPOINT",
            id="invalid-scheme",
        ),
        pytest.param(
            "http://catalog.example",
            "prod",
            None,
            "must use HTTPS",
            id="production-http",
        ),
        pytest.param(DEVELOPMENT_ENDPOINT, "dev", None, "COSMOS_KEY", id="missing-key"),
        pytest.param(DEVELOPMENT_ENDPOINT, "dev", "", "COSMOS_KEY", id="empty-key"),
    ],
)
def test_invalid_configuration_is_rejected_before_sdk_initialization(
    endpoint: str,
    environment: str,
    key: str | None,
    message: str,
    sdk: CosmosSDKDoubles,
) -> None:
    """Verify that invalid configuration fails before constructing SDK objects.

    Args:
        endpoint: The configured account URL.
        environment: The configured authentication mode.
        key: The configured emulator key.
        message: The expected validation message fragment.
        sdk: The Azure SDK doubles installed by the fixture.
    """

    async def connect() -> None:
        """Attempt to open a catalog with invalid configuration."""
        async with cosmos_connection.connect_to_catalog(endpoint, environment, key):
            pytest.fail("Invalid configuration opened a catalog connection")

    with pytest.raises(ValueError, match=message):
        asyncio.run(connect())

    sdk.client.assert_not_called()
    sdk.managed_identity.assert_not_called()
    sdk.cli.assert_not_called()


def test_startup_failure_closes_client_and_managed_identity(
    sdk: CosmosSDKDoubles,
) -> None:
    """Verify cleanup when client startup raises before the container is available.

    Args:
        sdk: The Azure SDK doubles installed by the fixture.
    """
    failure = CosmosHttpResponseError(status_code=503, message="Catalog unavailable")
    sdk.client_enter.side_effect = failure

    async def connect() -> None:
        """Attempt to open a catalog when SDK client startup fails."""
        async with cosmos_connection.connect_to_catalog(PRODUCTION_ENDPOINT, "prod"):
            pytest.fail("A failed client yielded a catalog container")

    with pytest.raises(CosmosHttpResponseError) as raised:
        asyncio.run(connect())

    assert raised.value is failure
    sdk.get_database_client.assert_not_called()
    sdk.client_close.assert_awaited_once()
    sdk.identity_exit.assert_awaited_once()
