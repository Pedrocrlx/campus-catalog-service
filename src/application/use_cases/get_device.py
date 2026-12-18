"""Retrieve a catalog configuration."""

from uuid import UUID

from application.ports.device_model_repository import DeviceModelRepository
from domain.device_model import DeviceModel


class GetDevice:
    """Find a device configuration by ID."""

    def __init__(self, repository: DeviceModelRepository) -> None:
        """Store the catalog repository.

        Args:
            repository: Catalog storage port.
        """
        self.repository: DeviceModelRepository = repository

    async def execute(self, device_id: UUID) -> DeviceModel | None:
        """Return the matching configuration, if present.

        Args:
            device_id: Configuration identifier.

        Returns:
            The configuration, or None when absent.
        """
        return await self.repository.get_by_id(device_id)
