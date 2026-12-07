from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_cors_allows_configured_origin():
    response = client.get("/health", headers={"Origin": settings.cors_origin})

    assert response.headers["access-control-allow-origin"] == settings.cors_origin


def test_cors_rejects_other_origin():
    response = client.get("/health", headers={"Origin": "http://evil.example"})

    assert "access-control-allow-origin" not in response.headers
