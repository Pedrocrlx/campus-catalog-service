"""List catalog device models using the supplied repository port."""

from application.ports.device_model_repository import (
    DeviceModelRepository,
)
from domain.device_model import DeviceModel


class ListDevices:
    """List the device models available in the catalog."""

    def __init__(self, repository: DeviceModelRepository) -> None:
        """Initialize the use case with a device model repository.

        Args:
            repository: The repository used to list catalog device models.
        """
        self.repository: DeviceModelRepository = repository

    async def execute(self) -> list[DeviceModel]:
        return await self.repository.list_all()
