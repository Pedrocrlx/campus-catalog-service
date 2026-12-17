"""Test how the Cosmos repository maps catalog documents."""

import asyncio
from collections.abc import AsyncIterator
from unittest.mock import Mock
from uuid import UUID

from azure.cosmos.aio import ContainerProxy

from adapters.outbound.cosmos_device_model_repository import (
    CosmosDeviceModelRepository,
)
from domain.device_model import DeviceModel


def test_list_all_maps_cosmos_document_to_device_model() -> None:
    """Verify that the repository maps a Cosmos document to a device model.

    The repository converts the document ID to a UUID and preserves the
    descriptive fields and specifications.
    """
    device_id = "00000000-0000-0000-0000-000000000001"

    async def documents() -> AsyncIterator[dict[str, object]]:
        """Yield one Cosmos document for the mapping test."""
        yield {
            "id": device_id,
            "name": "Campus laptop",
            "model": "MacBook Pro M2",
            "brand": "Apple",
            "category": "Laptop",
            "specifications": {"memory_gb": 16},
        }

    container = Mock(spec=ContainerProxy)
    container.query_items = Mock(return_value=documents())
    repository = CosmosDeviceModelRepository(container)

    devices = asyncio.run(repository.list_all())

    assert devices == [
        DeviceModel(
            id=UUID(device_id),
            name="Campus laptop",
            model="MacBook Pro M2",
            brand="Apple",
            category="Laptop",
            specifications={"memory_gb": 16},
        )
    ]


def test_list_all_returns_empty_list_when_container_is_empty() -> None:
    """Verify that a query with no documents returns an empty list."""

    async def documents() -> AsyncIterator[dict[str, object]]:
        """Simulate a Cosmos query that yields no documents."""
        rows: list[dict[str, object]] = []
        for row in rows:
            yield row

    container = Mock(spec=ContainerProxy)
    container.query_items = Mock(return_value=documents())
    repository = CosmosDeviceModelRepository(container)

    devices = asyncio.run(repository.list_all())

    assert devices == []
