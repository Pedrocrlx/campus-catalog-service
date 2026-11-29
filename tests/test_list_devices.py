"""Exercise the list-devices use case with an in-memory catalog.

The fake repository supplies known data so these tests can demonstrate the
application flow without HTTP requests or a database.
"""

import unittest
from uuid import UUID

from application.use_cases.list_devices import ListDevices
from domain.device_model import DeviceModel


class FakeDeviceModelRepository:
    """Implement the repository port using a list supplied by the test."""

    def __init__(self, devices: list[DeviceModel]) -> None:
        self.devices = devices

    async def list_all(self) -> list[DeviceModel]:
        return list(self.devices)


class ListDevicesTests(unittest.IsolatedAsyncioTestCase):
    async def test_returns_catalog_devices(self) -> None:
        # Arrange: supply a known catalog through the repository port.
        device = DeviceModel(
            id=UUID("00000000-0000-0000-0000-000000000001"),
            name="Campus laptop",
            model="MacBook Pro M2",
            brand="Apple",
            category="Laptop",
            specifications={"memory_gb": 16},
        )
        repository = FakeDeviceModelRepository([device])
        use_case = ListDevices(repository)

        # Act: execute the same use case an HTTP endpoint will call later.
        result = await use_case.execute()

        # Assert: callers receive the complete catalog data.
        self.assertEqual(result, [device])

    async def test_returns_empty_list_when_catalog_is_empty(self) -> None:
        repository = FakeDeviceModelRepository([])
        use_case = ListDevices(repository)

        result = await use_case.execute()

        self.assertEqual(result, [])
