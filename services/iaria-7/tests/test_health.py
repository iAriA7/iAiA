from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_health_endpoint_returns_service_status():
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "iaria-7"
    assert payload["status"] == "sovereign"
