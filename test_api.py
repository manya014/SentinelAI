from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_create_incident():
    response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Payment API HTTP 500",
            "service": "Payment API",
            "severity": "SEV-1",
            "description": "High error rate on checkout."
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Payment API HTTP 500"
    assert "id" in data
    print("Test create incident passed!")
    return data["id"]

def test_get_incidents():
    response = client.get("/api/v1/incidents/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    print("Test get incidents passed!")

if __name__ == "__main__":
    test_create_incident()
    test_get_incidents()
    print("All Phase 1 backend tests passed!")
