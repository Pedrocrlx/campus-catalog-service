"""Read catalog device configurations from Cosmos DB."""

from collections.abc import Mapping, Sequence
from typing import cast
from uuid import UUID

from azure.cosmos.aio import ContainerProxy

from domain.device_model import DeviceModel


class CosmosDeviceModelRepository:
    """Implement catalog reads using parameterized Cosmos queries."""

    def __init__(self, container: ContainerProxy) -> None:
        """Store the Cosmos container.

        Args:
            container: Cosmos container to query.
        """
        self.container: ContainerProxy = container

    async def list_all(
        self,
        brand: str | None = None,
        model: str | None = None,
        category: str | None = None,
    ) -> list[DeviceModel]:
        """Return configurations matching all supplied filters.

        Args:
            brand: Optional exact brand filter.
            model: Optional model substring filter.
            category: Optional exact category filter.

        Returns:
            Matching device configurations.
        """
        clauses: list[str] = []
        parameters: list[dict[str, object]] = []
        for field, value in (
            ("brand", brand),
            ("model", model),
            ("category", category),
        ):
            if value is not None:
                expression = (
                    f"CONTAINS(c.{field}, @{field}, true)"
                    if field == "model"
                    else f"STRINGEQUALS(c.{field}, @{field}, true)"
                )
                clauses.append(expression)
                parameters.append({"name": f"@{field}", "value": value})
        query = "SELECT * FROM c"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
            documents = self.container.query_items(query=query, parameters=parameters)
        else:
            documents = self.container.query_items(query=query)
        return [self._map(document) async for document in documents]

    async def get_by_id(self, device_id: UUID) -> DeviceModel | None:
        """Return the configuration with the supplied ID, if any.

        Args:
            device_id: Configuration identifier.

        Returns:
            The configuration, or None when absent.
        """
        documents = self.container.query_items(
            query="SELECT * FROM c WHERE c.id = @id",
            parameters=[{"name": "@id", "value": str(device_id)}],
        )
        async for document in documents:
            return self._map(document)
        return None

    @staticmethod
    def _map(document: dict[str, object]) -> DeviceModel:
        """Convert a Cosmos document to a domain configuration.

        Args:
            document: Document returned by Cosmos.

        Returns:
            The mapped configuration.

        Raises:
            ValueError: If document values have invalid types.
            KeyError: If a required field is missing.
        """
        fields = [document[key] for key in ("id", "name", "model", "brand", "category")]
        if not all(isinstance(value, str) for value in fields):
            raise ValueError("Invalid catalog document fields")
        device_id, name, model, brand, category = fields
        assert isinstance(device_id, str)
        assert isinstance(name, str)
        assert isinstance(model, str)
        assert isinstance(brand, str)
        assert isinstance(category, str)
        raw_specifications = document["specifications"]
        if not isinstance(raw_specifications, dict):
            raise ValueError("Invalid catalog specifications")
        specifications: dict[str, str | int | bool | list[str]] = {}
        for key, value in cast(Mapping[object, object], raw_specifications).items():
            if not isinstance(key, str):
                raise ValueError("Invalid specification key")
            if isinstance(value, (str, int, bool)):
                specifications[key] = value
            elif isinstance(value, list):
                items: list[str] = []
                for item in cast(Sequence[object], value):
                    if not isinstance(item, str):
                        raise ValueError("Invalid specification value")
                    items.append(item)
                specifications[key] = items
            else:
                raise ValueError("Invalid specification value")
        return DeviceModel(
            id=UUID(device_id),
            name=name,
            model=model,
            brand=brand,
            category=category,
            specifications=specifications,
        )
