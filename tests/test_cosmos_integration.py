"""Exercise catalog queries against an explicitly configured test database."""

import asyncio
import json
import os
from contextlib import nullcontext
from typing import cast
from unittest.mock import patch
from uuid import UUID, uuid4

import azure.functions as func
import pytest
from azure.cosmos import PartitionKey
from azure.cosmos.aio import CosmosClient

import function_app
from adapters.outbound.cosmos_device_model_repository import CosmosDeviceModelRepository


@pytest.mark.skipif(
    not os.getenv("CATALOG_TEST_COSMOS_ENDPOINT")
    or not os.getenv("CATALOG_TEST_COSMOS_KEY")
    or not os.getenv("CATALOG_TEST_COSMOS_DATABASE"),
    reason="Dedicated Cosmos test database is not configured",
)
def test_cosmos_queries_and_details() -> None:
    """Query isolated seeded data using the actual Cosmos SDK and engine."""

    async def run() -> None:
        """Create and remove a temporary container in the test database."""
        async with CosmosClient(
            os.environ["CATALOG_TEST_COSMOS_ENDPOINT"],
            credential=os.environ["CATALOG_TEST_COSMOS_KEY"],
        ) as client:
            database = client.get_database_client(
                os.environ["CATALOG_TEST_COSMOS_DATABASE"]
            )
            container_name = f"catalog-test-{uuid4()}"
            container = await database.create_container(
                id=container_name, partition_key=PartitionKey(path="/id")
            )
            try:
                ids = [str(uuid4()), str(uuid4()), str(uuid4())]
                for index, device_id in enumerate(ids):
                    _ = await container.create_item(
                        {
                            "id": device_id,
                            "name": "Test device",
                            "model": "MacBook Pro" if index < 2 else "EOS",
                            "brand": "Apple" if index < 2 else "Canon",
                            "category": "Laptop" if index < 2 else "Camera",
                            "specifications": {"variant": index},
                        }
                    )
                repository = CosmosDeviceModelRepository(container)
                assert len(await repository.list_all(brand="apple")) == 2
                assert len(await repository.list_all(model="book")) == 2
                assert len(await repository.list_all(category="laptop")) == 2
                assert (
                    len(
                        await repository.list_all(
                            brand="APPLE", model="book", category="Laptop"
                        )
                    )
                    == 2
                )
                assert await repository.list_all(brand="Canon", category="Laptop") == []
                result = await repository.get_by_id(UUID(ids[1]))
                assert result is not None and result.specifications == {"variant": 1}
                assert await repository.get_by_id(uuid4()) is None
                with (
                    patch.object(
                        function_app,
                        "connect_to_catalog",
                        return_value=nullcontext(container),
                    ),
                    patch.dict(os.environ, {"COSMOS_ENDPOINT": "https://test.invalid"}),
                ):
                    list_request = func.HttpRequest(
                        "GET",
                        "http://localhost/devices",
                        body=b"",
                        params={
                            "brand": "Apple",
                            "model": "book",
                            "category": "Laptop",
                        },
                    )
                    listing = await function_app.get_devices(list_request)
                    assert listing.status_code == 200
                    devices = cast(
                        list[dict[str, object]], json.loads(listing.get_body())
                    )
                    assert len(devices) == 2
                    assert {item["id"] for item in devices} == set(ids[:2])
                    detail_request = func.HttpRequest(
                        "GET",
                        "http://localhost/devices/" + ids[1],
                        body=b"",
                        route_params={"id": ids[1]},
                    )
                    detail = await function_app.get_device_by_id(detail_request)
                    assert detail.status_code == 200
                    assert json.loads(detail.get_body())["specifications"] == {
                        "variant": 1
                    }
            finally:
                await database.delete_container(container_name)

    asyncio.run(run())
