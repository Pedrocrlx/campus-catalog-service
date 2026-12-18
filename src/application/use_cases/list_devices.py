"""List catalog configurations through the repository port."""

from application.ports.device_model_repository import DeviceModelRepository
from domain.device_model import DeviceModel


class ListDevices:
    """List device configurations."""

    def __init__(self, repository: DeviceModelRepository) -> None:
        """Store the catalog repository.

        Args:
            repository: Catalog storage port.
        """
        self.repository: DeviceModelRepository = repository

    async def execute(
        self,
        brand: str | None = None,
        model: str | None = None,
        category: str | None = None,
    ) -> list[DeviceModel]:
        """Return configurations matching optional filters.

        Args:
            brand: Optional exact brand filter.
            model: Optional model substring filter.
            category: Optional exact category filter.

        Returns:
            Matching device configurations.
        """
        return await self.repository.list_all(
            brand=brand, model=model, category=category
        )
