from fastapi.testclient import TestClient

from app.main import app


def test_docs_available(client: TestClient):
    response = client.get("/docs")
    assert response.status_code == 200
    assert "swagger" in response.text.lower()


def test_openapi_available(client: TestClient):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert response.json()["info"]["title"] == "Quan ly cong viec"
