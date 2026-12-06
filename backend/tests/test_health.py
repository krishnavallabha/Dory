from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_unknown_host_rejected():
    response = client.get("/health", headers={"Host": "evil.com"})
    assert response.status_code == 400
