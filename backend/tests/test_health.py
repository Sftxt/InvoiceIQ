from fastapi.testclient import TestClient

from app.api.routes import health
from app.main import app

client = TestClient(app)


def test_health_reports_connected_database(monkeypatch) -> None:
    monkeypatch.setattr(health, "check_database_connection", lambda: True)

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_health_reports_unavailable_database(monkeypatch) -> None:
    monkeypatch.setattr(health, "check_database_connection", lambda: False)

    response = client.get("/api/health")

    assert response.status_code == 503
    assert response.json() == {
        "detail": {"status": "degraded", "database": "unavailable"}
    }