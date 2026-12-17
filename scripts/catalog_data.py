"""Read catalog documents and check their IDs before seeding or testing."""

import json
from pathlib import Path
from typing import cast
from uuid import UUID

type Device = dict[str, object]


def device_ids(devices: list[Device]) -> set[str]:
    ids: set[str] = set()
    for device in devices:
        device_id = device.get("id")
        if not isinstance(device_id, str) or str(UUID(device_id)) != device_id:
            raise ValueError(f"Invalid device ID: {device_id}")
        if device_id in ids:
            raise ValueError(f"Duplicate device ID: {device_id}")
        ids.add(device_id)
    return ids


def read_seed() -> list[Device]:
    devices = cast(list[Device], json.loads(Path("seed.json").read_text()))
    if not devices:
        raise ValueError("The seed catalog is empty.")
    return devices
