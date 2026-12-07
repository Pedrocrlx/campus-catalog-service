"""Expose catalog HTTP endpoints and wire application dependencies."""

import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from adapters.outbound.cosmos_connection import connect_to_catalog
from adapters.outbound.cosmos_device_model_repository import (
    CosmosDeviceModelRepository,
)
from application.use_cases.list_devices import ListDevices
from domain.device_model import DeviceModel


class CatalogApp(FastAPI):
    """Store the catalog dependencies initialized at startup.

    Attributes:
        list_devices: The device-listing use case while the app is running.
    """

    list_devices: ListDevices | None = None


@asynccontextmanager
async def lifespan(app: CatalogApp) -> AsyncGenerator[None]:
    """Manage the Cosmos DB connection for the lifetime of the application.

    Initialize the device-listing use case at startup and close the Cosmos DB
    connection when the application shuts down.

    Args:
        app: The Catalog application that holds the device-listing use case.

    Yields:
        None: Control returns to FastAPI while the Cosmos DB connection stays open.
    """
    async with connect_to_catalog(
        endpoint=os.environ["COSMOS_ENDPOINT"],
        environment=os.environ.get("APP_ENV", "dev"),
        key=os.environ.get("COSMOS_KEY"),
    ) as container:
        repository = CosmosDeviceModelRepository(container)
        app.list_devices = ListDevices(repository)

        try:
            yield
        finally:
            app.list_devices = None


app = CatalogApp(
    title="Campus Catalog Service",
    lifespan=lifespan,
)


@app.get("/devices", response_model=list[DeviceModel])
async def get_devices() -> list[DeviceModel]:
    """Return catalog models publicly.

    Returns:
        The catalog device models.

    Raises:
        HTTPException: If the Catalog application has not started.
    """
    list_devices = app.list_devices
    if list_devices is None:
        raise HTTPException(status_code=503, detail="Catalog is not initialized.")
    return await list_devices.execute()


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
