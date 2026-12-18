"""Verify that the catalog use case preserves distinct device configurations."""

import asyncio
from copy import deepcopy
from operator import attrgetter
from uuid import UUID

from application.use_cases.list_devices import ListDevices
from domain.device_model import DeviceModel


class InMemoryDeviceModelRepository:
    """Provide device models from memory through the repository port."""

    def __init__(self, models: list[DeviceModel]) -> None:
        """Store independent copies of the test models.

        Args:
            models: The catalog entries to store.
        """
        self._models: list[DeviceModel] = deepcopy(models)

    async def list_all(self) -> list[DeviceModel]:
        """Read the stored configurations.

        Returns:
            All models in the in-memory catalog.
        """
        return self._models


def test_execute_preserves_both_configurations_of_the_same_model() -> None:
    """Verify that listing preserves IDs, metadata, and specifications."""
    configurations = [
        DeviceModel(
            id=UUID("00000000-0000-0000-0000-000000000001"),
            name="Campus laptop",
            model="MacBook Pro M2",
            brand="Apple",
            category="Laptop",
            specifications={"memory_gb": 16, "storage_gb": 512},
        ),
        DeviceModel(
            id=UUID("00000000-0000-0000-0000-000000000002"),
            name="Campus laptop",
            model="MacBook Pro M2",
            brand="Apple",
            category="Laptop",
            specifications={"memory_gb": 32, "storage_gb": 1024},
        ),
    ]
    use_case = ListDevices(InMemoryDeviceModelRepository(configurations))

    models = asyncio.run(use_case.execute())

    assert sorted(models, key=attrgetter("id")) == configurations
