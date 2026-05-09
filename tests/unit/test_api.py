from fastapi.testclient import TestClient

from api.main import app
from core.config.loader import ConfigLoader

client = TestClient(app)

def test_health_check_unprotected():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_protected_routes_without_key():
    response = client.get("/stats")
    assert response.status_code == 403 or response.status_code == 401

def test_protected_routes_with_valid_key(monkeypatch):
    # Mock config to have a known key
    config = ConfigLoader.load()
    if not config.api_key:
        config.api_key = "test_key"

    def mock_load(*args):
        return config

    monkeypatch.setattr("api.main.ConfigLoader.load", mock_load)

    # Needs dependencies mock or it will fail because db doesn't exist
    response = client.get("/stats", headers={"X-API-Key": config.api_key})
    # Might fail with 500 if DB is missing, but should NOT be 401/403
    assert response.status_code != 401
    assert response.status_code != 403
