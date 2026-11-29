"""Define the interface storage adapters implement to list device models."""

from typing import Protocol
from domain.device_model import DeviceModel


class DeviceModelRepository(Protocol):
    async def list_all(self) -> list[DeviceModel]:
        ...
