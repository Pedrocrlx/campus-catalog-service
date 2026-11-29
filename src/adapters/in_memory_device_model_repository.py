"""Supply sample catalog models for local exploration without Cosmos DB.

This adapter implements the DeviceModelRepository port using in-memory data.
The sample models are demonstration data, not actual campus inventory.
"""

from uuid import UUID

from domain.device_model import DeviceModel


class InMemoryDeviceModelRepository:
    async def list_all(self) -> list[DeviceModel]:
        return [
            DeviceModel(
                id=UUID("00000000-0000-0000-0000-000000000001"),
                name="Sample campus laptop",
                model="MacBook Pro M2",
                brand="Apple",
                category="Laptop",
                specifications={"memory_gb": 16},
            ),
            DeviceModel(
                id=UUID("00000000-0000-0000-0000-000000000002"),
                name="Sample campus tablet",
                model="Galaxy Tab S9",
                brand="Samsung",
                category="Tablet",
                specifications={"storage_gb": 128},
            ),
        ]
