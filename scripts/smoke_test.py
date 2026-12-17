"""Check the public catalog after deployment, allowing time for a cold start."""

import json
import sys
import time
from http.client import HTTPResponse
from typing import cast
from urllib.request import urlopen

from scripts.catalog_data import Device, device_ids, read_seed


def get_json(url: str) -> object:
    with cast(HTTPResponse, urlopen(url, timeout=15)) as response:
        return cast(object, json.load(response))


def check_catalog(devices_url: str, expected_ids: set[str]) -> None:
    health_url = devices_url.removesuffix("/devices") + "/health"
    if get_json(health_url) != {"status": "ok"}:
        raise ValueError(f"Unexpected response from {health_url}")

    devices = get_json(devices_url)
    if not isinstance(devices, list):
        raise ValueError(f"Expected a JSON array from {devices_url}")
    found = device_ids(cast(list[Device], devices))
    missing = expected_ids - found
    if missing:
        raise ValueError(f"Missing device IDs: {sorted(missing)}")
    print(f"Health OK. Found all {len(expected_ids)} seed IDs at {devices_url}.")


def main(devices_url: str) -> None:
    expected_ids = device_ids(read_seed())
    deadline = time.monotonic() + 90
    while True:
        try:
            check_catalog(devices_url, expected_ids)
            return
        except (OSError, ValueError) as error:
            if time.monotonic() >= deadline:
                raise
            print(f"{error}. Retrying in 5 seconds.")
            time.sleep(5)


if __name__ == "__main__":
    main(sys.argv[1])
