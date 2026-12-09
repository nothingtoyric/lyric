from fastapi.testclient import TestClient

from customer_service.main import app


def test_health_returns_service_name():
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "customer_service"}
