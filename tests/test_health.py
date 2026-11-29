"""Check that the public health endpoint reports the application is running."""

from fastapi.testclient import TestClient

from main import app


def test_health_check_is_public_and_returns_ok() -> None:
    """Demonstrate a pytest test by calling the API without credentials."""
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
