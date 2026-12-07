"""Expose catalog HTTP endpoints and wire application dependencies."""

import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from adapters.outbound.cosmos_connection import connect_to_catalog
from adapters.outbound.cosmos_device_model_repository import (
    CosmosDeviceModelRepository,
)
from application.use_cases.list_devices import ListDevices
from domain.device_model import DeviceModel


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Manage the Cosmos DB connection for the lifetime of the application.

    Initialize the device-listing use case at startup and close the Cosmos DB
    connection when the application shuts down.

    Args:
        app: The FastAPI application whose state holds the device-listing use case.

    Yields:
        None: Control returns to FastAPI while the Cosmos DB connection stays open.
    """
    async with connect_to_catalog(
        endpoint=os.environ["COSMOS_ENDPOINT"],
        environment=os.environ.get("APP_ENV", "dev"),
        key=os.environ.get("COSMOS_KEY"),
    ) as container:
        repository = CosmosDeviceModelRepository(container)
        app.state.list_devices = ListDevices(repository)

        yield


app = FastAPI(
    title="Campus Catalog Service",
    lifespan=lifespan,
)


@app.get("/devices", response_model=list[DeviceModel])
async def get_devices(request: Request) -> list[DeviceModel]:
    """Return catalog models publicly."""
    list_devices: ListDevices = request.app.state.list_devices
    return await list_devices.execute()


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
