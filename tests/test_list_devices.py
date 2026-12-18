"""Verify that the catalog use case preserves distinct device configurations."""

import asyncio
from copy import deepcopy
from operator import attrgetter
from uuid import UUID

from application.use_cases.get_device import GetDevice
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
        self.filters: dict[str, str | None] = {}

    async def list_all(
        self,
        brand: str | None = None,
        model: str | None = None,
        category: str | None = None,
    ) -> list[DeviceModel]:
        """Record the requested filters and return the prepared result.

        Args:
            brand: Requested brand.
            model: Requested model substring.
            category: Requested category.

        Returns:
            All models in the in-memory catalog.
        """
        self.filters = {"brand": brand, "model": model, "category": category}
        return self._models

    async def get_by_id(self, device_id: UUID) -> DeviceModel | None:
        """Find a stored configuration.

        Args:
            device_id: Requested configuration identifier.

        Returns:
            The matching configuration, if present.
        """
        return next((model for model in self._models if model.id == device_id), None)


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


def test_filtered_list_forwards_filters_to_repository() -> None:
    """Forward all supplied filters to the repository."""
    repository = InMemoryDeviceModelRepository([])
    result = asyncio.run(ListDevices(repository).execute("Apple", "book", "Laptop"))
    assert result == []
    assert repository.filters == {
        "brand": "Apple",
        "model": "book",
        "category": "Laptop",
    }


def test_get_device_forwards_identifier() -> None:
    """Return the configuration requested by ID."""
    device = DeviceModel(
        id=UUID("00000000-0000-0000-0000-000000000001"),
        name="Campus laptop",
        model="MacBook Pro M2",
        brand="Apple",
        category="Laptop",
    )
    use_case = GetDevice(InMemoryDeviceModelRepository([device]))
    assert asyncio.run(use_case.execute(device.id)) == device
    assert asyncio.run(use_case.execute(UUID(int=2))) is None
