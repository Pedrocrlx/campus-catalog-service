"""Check the public catalog routes and responses using an in-memory catalog."""

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from contextlib import nullcontext
from pathlib import Path
from typing import cast
from unittest.mock import MagicMock, patch

import azure.functions as func
import pytest
from azure.core.exceptions import AzureError
from azure.functions.decorators.http import HttpTrigger

import function_app

type Handler = Callable[[func.HttpRequest], Awaitable[func.HttpResponse]]
type Document = dict[str, object]


def test_routes_are_public_and_get_only() -> None:
    host = Path("src/host.json").read_text()
    assert json.loads(host)["extensions"]["http"]["routePrefix"] == ""

    routes: set[str | None] = set()
    for function in function_app.app.get_functions():
        trigger = function.get_trigger()
        assert isinstance(trigger, HttpTrigger)
        routes.add(trigger.route)
        assert trigger.methods == [func.HttpMethod.GET]
        assert trigger.auth_level == func.AuthLevel.ANONYMOUS
    assert routes == {"devices", "health"}


def test_health_returns_ok() -> None:
    request = func.HttpRequest("GET", "http://localhost/health", body=b"")
    response = asyncio.run(cast(Handler, function_app.health_check)(request))

    assert response.status_code == 200
    assert json.loads(response.get_body()) == {"status": "ok"}


class FakeContainer:
    def __init__(self, documents: list[Document]) -> None:
        self.documents: list[Document] = documents

    async def query_items(self, query: str) -> AsyncIterator[Document]:
        assert query
        for document in self.documents:
            yield document


@pytest.fixture
def catalog(monkeypatch: pytest.MonkeyPatch) -> Iterator[MagicMock]:
    monkeypatch.setenv("COSMOS_ENDPOINT", "https://example.org")
    monkeypatch.setenv("APP_ENV", "prod")
    monkeypatch.delenv("COSMOS_KEY", raising=False)

    with patch.object(function_app, "connect_to_catalog") as connect:
        connect.return_value = nullcontext(FakeContainer([]))
        yield connect


def get_devices() -> func.HttpResponse:
    request = func.HttpRequest("GET", "http://localhost/devices", body=b"")
    return asyncio.run(cast(Handler, function_app.get_devices)(request))


def test_listing_preserves_device_id_and_excludes_cosmos_metadata(
    catalog: MagicMock,
) -> None:
    device: Document = {
        "id": "00000000-0000-0000-0000-000000000001",
        "name": "Campus laptop",
        "model": "MacBook Pro M2",
        "brand": "Apple",
        "category": "Laptop",
        "specifications": {"memory_gb": 16},
    }
    catalog.return_value = nullcontext(FakeContainer([{**device, "_etag": "private"}]))

    response = get_devices()

    assert response.status_code == 200
    assert response.mimetype == "application/json"
    assert json.loads(response.get_body()) == [device]


@pytest.mark.usefixtures("catalog")
def test_empty_catalog_returns_empty_list() -> None:
    response = get_devices()

    assert response.status_code == 200
    assert json.loads(response.get_body()) == []


def test_production_connects_without_a_cosmos_key(catalog: MagicMock) -> None:
    _ = get_devices()

    catalog.assert_called_once_with(
        endpoint="https://example.org", environment="prod", key=None
    )


def test_cosmos_failure_returns_503(catalog: MagicMock) -> None:
    catalog.side_effect = AzureError("private connection details")

    response = get_devices()

    assert response.status_code == 503
    assert json.loads(response.get_body()) == {"detail": "Catalog unavailable."}


def test_invalid_configuration_returns_500(catalog: MagicMock) -> None:
    catalog.side_effect = ValueError("private configuration details")

    response = get_devices()

    assert response.status_code == 500
    assert json.loads(response.get_body()) == {"detail": "Catalog error."}
