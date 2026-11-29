"""List catalog device models using the supplied repository port."""

from application.ports.device_model_repository import (
    DeviceModelRepository,
)
from domain.device_model import DeviceModel


class ListDevices:

    def __init__(self, repository: DeviceModelRepository):
        self.repository = repository

    async def execute(self) -> list[DeviceModel]:
        return await self.repository.list_all()

