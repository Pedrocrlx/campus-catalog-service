"""Expose the public catalog through Azure Functions HTTP triggers."""

import json
import logging
import os
from dataclasses import asdict

import azure.functions as func
from azure.core.exceptions import AzureError

from adapters.outbound.cosmos_connection import connect_to_catalog
from adapters.outbound.cosmos_device_model_repository import CosmosDeviceModelRepository
from application.use_cases.list_devices import ListDevices

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)


@app.route(route="devices", methods=["GET"])
async def get_devices(req: func.HttpRequest) -> func.HttpResponse:
    """List device configurations without exposing Cosmos metadata or errors."""
    try:
        async with connect_to_catalog(
            endpoint=os.environ["COSMOS_ENDPOINT"],
            environment=os.environ.get("APP_ENV", "dev"),
            key=os.environ.get("COSMOS_KEY"),
        ) as container:
            devices = await ListDevices(
                CosmosDeviceModelRepository(container)
            ).execute()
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


@app.route(route="health", methods=["GET"])
async def health_check(req: func.HttpRequest) -> func.HttpResponse:
    """Check host liveness independently of Cosmos DB."""
    return func.HttpResponse('{"status":"ok"}', mimetype="application/json")
