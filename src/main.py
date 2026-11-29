"""Expose public catalog HTTP endpoints and wire the application dependencies.

The catalog currently uses sample data from an in-memory repository.
"""

from fastapi import FastAPI

from adapters.in_memory_device_model_repository import InMemoryDeviceModelRepository
from application.use_cases.list_devices import ListDevices
from domain.device_model import DeviceModel

app = FastAPI(title="Campus Catalog Service")
list_devices = ListDevices(InMemoryDeviceModelRepository())


@app.get("/devices", response_model=list[DeviceModel])
async def get_devices() -> list[DeviceModel]:
    """Return catalog models publicly, without requiring authentication."""
    return await list_devices.execute()


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
