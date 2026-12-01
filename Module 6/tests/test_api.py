from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_summary_shape():
    response = client.get("/api/dashboard/summary")
    assert response.status_code == 200
    data = response.json()
    assert "vehicle_count" in data
    assert "occupancy_percentage" in data

def test_roads_and_parking():
    assert client.get("/api/roads").status_code == 200
    assert client.get("/api/parking").status_code == 200

def test_report_period_validation():
    response = client.get("/api/reports/yearly")
    assert response.status_code == 400
