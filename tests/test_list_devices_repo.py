"""Test how the Cosmos repository maps catalog documents."""

import asyncio
from collections.abc import AsyncIterator
from unittest.mock import Mock
from uuid import UUID

import pytest
from azure.cosmos.aio import ContainerProxy
from azure.cosmos.exceptions import CosmosHttpResponseError

from adapters.outbound.cosmos_device_model_repository import (
    CosmosDeviceModelRepository,
)
from domain.device_model import DeviceModel


async def query_results(
    *documents: dict[str, object],
    failure: CosmosHttpResponseError | None = None,
) -> AsyncIterator[dict[str, object]]:
    """Simulate asynchronous Cosmos query results.

    Args:
        *documents: Documents to return before the query ends.
        failure: An optional SDK error raised while consuming the query.

    Yields:
        The supplied Cosmos documents.

    Raises:
        CosmosHttpResponseError: If a query failure was supplied.
    """
    for document in documents:
        yield document
    if failure is not None:
        raise failure


def test_list_all_maps_documents_with_category_specific_specifications() -> None:
    """Verify UUID conversion and complete mapping across device categories."""
    laptop_id = "00000000-0000-0000-0000-000000000001"
    camera_id = "00000000-0000-0000-0000-000000000002"
    documents = query_results(
        {
            "id": laptop_id,
            "name": "Campus laptop",
            "model": "MacBook Pro M2",
            "brand": "Apple",
            "category": "Laptop",
            "specifications": {"memory_gb": 16, "storage_gb": 512},
        },
        {
            "id": camera_id,
            "name": "Campus camera",
            "model": "EOS R50",
            "brand": "Canon",
            "category": "Camera",
            "specifications": {"megapixels": 24, "lens_mount": "RF"},
        },
    )

    container = Mock(spec=ContainerProxy, query_items=Mock(return_value=documents))
    repository = CosmosDeviceModelRepository(container)

    devices = asyncio.run(repository.list_all())

    assert devices == [
        DeviceModel(
            id=UUID(laptop_id),
            name="Campus laptop",
            model="MacBook Pro M2",
            brand="Apple",
            category="Laptop",
            specifications={"memory_gb": 16, "storage_gb": 512},
        ),
        DeviceModel(
            id=UUID(camera_id),
            name="Campus camera",
            model="EOS R50",
            brand="Canon",
            category="Camera",
            specifications={"megapixels": 24, "lens_mount": "RF"},
        ),
    ]


def test_list_all_returns_empty_list_when_container_is_empty() -> None:
    """Verify that a query with no documents returns an empty list."""

    container = Mock(
        spec=ContainerProxy, query_items=Mock(return_value=query_results())
    )
    repository = CosmosDeviceModelRepository(container)

    devices = asyncio.run(repository.list_all())

    assert devices == []


def test_list_all_propagates_a_failure_while_reading_query_results() -> None:
    """Verify that a deferred Cosmos read error reaches the caller."""
    failure = CosmosHttpResponseError(status_code=503, message="Catalog unavailable")
    container = Mock(
        spec=ContainerProxy,
        query_items=Mock(return_value=query_results(failure=failure)),
    )
    repository = CosmosDeviceModelRepository(container)

    with pytest.raises(CosmosHttpResponseError) as raised:
        _ = asyncio.run(repository.list_all())

    assert raised.value is failure


def test_filters_are_combined_and_parameterized() -> None:
    """Verify filter values are passed as parameters to Cosmos."""
    query_items = Mock(return_value=query_results())
    container = Mock(spec=ContainerProxy, query_items=query_items)
    repository = CosmosDeviceModelRepository(container)
    assert (
        asyncio.run(
            repository.list_all(brand="Apple", model="Mac'Book", category="Laptop")
        )
        == []
    )
    query_items.assert_called_once_with(
        query=(
            "SELECT * FROM c WHERE STRINGEQUALS(c.brand, @brand, true) AND "
            "CONTAINS(c.model, @model, true) AND STRINGEQUALS(c.category, @category, true)"
        ),
        parameters=[
            {"name": "@brand", "value": "Apple"},
            {"name": "@model", "value": "Mac'Book"},
            {"name": "@category", "value": "Laptop"},
        ],
    )


def test_get_by_id_queries_identifier_and_returns_none() -> None:
    """Verify missing IDs use a parameterized query and return no model."""
    query_items = Mock(return_value=query_results())
    container = Mock(spec=ContainerProxy, query_items=query_items)
    device_id = UUID("00000000-0000-0000-0000-000000000001")
    assert (
        asyncio.run(CosmosDeviceModelRepository(container).get_by_id(device_id)) is None
    )
    query_items.assert_called_once_with(
        query="SELECT * FROM c WHERE c.id = @id",
        parameters=[{"name": "@id", "value": str(device_id)}],
    )
