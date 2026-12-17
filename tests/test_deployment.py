"""Check repeat imports and the public catalog deployment checks."""

import asyncio
from unittest.mock import AsyncMock, Mock, patch

import pytest
from azure.cosmos.aio import ContainerProxy
from azure.cosmos.exceptions import CosmosResourceExistsError
from scripts.catalog_data import read_seed
from scripts.seed_catalog import seed
from scripts.smoke_test import check_catalog


def test_seed_skips_existing_ids_and_continues() -> None:
    container = Mock(spec=ContainerProxy)
    create = AsyncMock(side_effect=[CosmosResourceExistsError(), {}])
    container.create_item = create
    devices = read_seed()[:2]

    created = asyncio.run(seed(container, devices))

    assert created == 1
    create.assert_called_with(body=devices[1])


def test_duplicate_ids_fail_before_writing() -> None:
    container = Mock(spec=ContainerProxy)
    device = read_seed()[0]

    with pytest.raises(ValueError, match="Duplicate device ID"):
        _ = asyncio.run(seed(container, [device, device]))

    assert not container.mock_calls


def test_smoke_test_rejects_missing_models() -> None:
    with patch("scripts.smoke_test.get_json", side_effect=[{"status": "ok"}, []]):
        with pytest.raises(ValueError, match="Missing device IDs"):
            check_catalog("https://example.org/devices", {"missing"})
