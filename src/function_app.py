"""Expose the public catalog through Azure Functions HTTP triggers."""

import json
import logging
import os
from dataclasses import asdict
from uuid import UUID

import azure.functions as func
from azure.core.exceptions import AzureError

from adapters.outbound.cosmos_connection import connect_to_catalog
from adapters.outbound.cosmos_device_model_repository import CosmosDeviceModelRepository
from application.use_cases.get_device import GetDevice
from application.use_cases.list_devices import ListDevices

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)


async def get_devices(req: func.HttpRequest) -> func.HttpResponse:
    """List device configurations without exposing Cosmos metadata or errors."""
    try:
        async with connect_to_catalog(
            endpoint=os.environ["COSMOS_ENDPOINT"],
            environment=os.environ.get("APP_ENV", "dev"),
            key=os.environ.get("COSMOS_KEY"),
        ) as container:
            devices = await ListDevices(CosmosDeviceModelRepository(container)).execute(
                brand=req.params.get("brand"),
                model=req.params.get("model"),
                category=req.params.get("category"),
            )
    except AzureError, TimeoutError, ConnectionError:
        logging.exception("Catalog read failed")
        return func.HttpResponse(
            '{"detail":"Catalog unavailable."}',
            status_code=503,
            mimetype="application/json",
        )

    except ValueError, KeyError, TypeError:
        logging.exception("Invalid catalog configuration or document")
        return func.HttpResponse(
            '{"detail":"Catalog error."}', status_code=500, mimetype="application/json"
        )

    return func.HttpResponse(
        json.dumps([asdict(device) for device in devices], default=str),
        mimetype="application/json",
    )


async def get_device_by_id(req: func.HttpRequest) -> func.HttpResponse:
    """Return public details for a single device configuration."""
    try:
        device_id = UUID(req.route_params.get("id", ""))
    except ValueError:
        return func.HttpResponse(
            '{"detail":"Invalid device ID."}',
            status_code=400,
            mimetype="application/json",
        )
    try:
        async with connect_to_catalog(
            endpoint=os.environ["COSMOS_ENDPOINT"],
            environment=os.environ.get("APP_ENV", "dev"),
            key=os.environ.get("COSMOS_KEY"),
        ) as container:
            device = await GetDevice(CosmosDeviceModelRepository(container)).execute(
                device_id
            )
    except AzureError, TimeoutError, ConnectionError:
        logging.exception("Catalog read failed")
        return func.HttpResponse(
            '{"detail":"Catalog unavailable."}',
            status_code=503,
            mimetype="application/json",
        )
    except ValueError, KeyError, TypeError:
        logging.exception("Invalid catalog configuration or document")
        return func.HttpResponse(
            '{"detail":"Catalog error."}', status_code=500, mimetype="application/json"
        )
    if device is None:
        return func.HttpResponse(
            '{"detail":"Device not found."}',
            status_code=404,
            mimetype="application/json",
        )
    return func.HttpResponse(
        json.dumps(asdict(device), default=str), mimetype="application/json"
    )


async def health_check(req: func.HttpRequest) -> func.HttpResponse:
    """Check host liveness independently of Cosmos DB."""
    _ = req  # Azure binds the HTTP trigger to this parameter by name.
    return func.HttpResponse('{"status":"ok"}', mimetype="application/json")


# Register routes separately so the SDK's builders do not replace typed handlers.
app.route(route="devices", methods=["GET"])(get_devices)
app.route(route="devices/{id}", methods=["GET"])(get_device_by_id)
app.route(route="health", methods=["GET"])(health_check)
