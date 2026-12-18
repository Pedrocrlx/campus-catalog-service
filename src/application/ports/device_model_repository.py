"""Define the catalog persistence contract."""

from typing import Protocol
from uuid import UUID

from domain.device_model import DeviceModel


class DeviceModelRepository(Protocol):
    """Read device configurations from persistent storage."""

    async def list_all(
        self,
        brand: str | None = None,
        model: str | None = None,
        category: str | None = None,
    ) -> list[DeviceModel]:
        """List configurations matching the supplied filters.

        Args:
            brand: Optional exact brand filter.
            model: Optional model substring filter.
            category: Optional exact category filter.

        Returns:
            Matching device configurations.
        """
        ...

    async def get_by_id(self, device_id: UUID) -> DeviceModel | None:
        """Find a configuration by its identifier.

        Args:
            device_id: Configuration identifier.

        Returns:
            The configuration, or None when absent.
        """
        ...
