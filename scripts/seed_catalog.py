"""Add missing catalog models to Cosmos DB using the signed-in Azure CLI user."""

import asyncio
import sys

from azure.cosmos.aio import ContainerProxy
from azure.cosmos.exceptions import CosmosResourceExistsError
from azure.identity.aio import AzureCliCredential
from scripts.catalog_data import Device, device_ids, read_seed

from adapters.outbound.cosmos_connection import open_catalog


async def seed(container: ContainerProxy, devices: list[Device]) -> int:
    """Preserve existing documents, including edits made after the first import."""
    _ = device_ids(devices)
    created = 0
    for device in devices:
        try:
            _ = await container.create_item(body=device)
        except CosmosResourceExistsError:
            continue
        created += 1
    return created


async def main(endpoint: str) -> None:
    devices = read_seed()
    print(f"Seeding {endpoint}campus-catalog/catalog-data")
    async with open_catalog(endpoint, AzureCliCredential) as container:
        created = await seed(container, devices)
    print(f"Created {created} models. Skipped {len(devices) - created} existing IDs.")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
