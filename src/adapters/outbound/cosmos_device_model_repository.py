"""Read catalog device models from Cosmos DB."""

from uuid import UUID

from azure.cosmos.aio import ContainerProxy

from domain.device_model import DeviceModel


class CosmosDeviceModelRepository:
    def __init__(self, container: ContainerProxy) -> None:
        self.container = container

    async def list_all(self) -> list[DeviceModel]:
        documents = self.container.query_items(
            query="SELECT * FROM c",
        )

        return [
            DeviceModel(
                id=UUID(document["id"]),
                name=document["name"],
                model=document["model"],
                brand=document["brand"],
                category=document["category"],
                specifications=document["specifications"],
            )
            async for document in documents
        ]
