import pytest
import os
from app import app
from database import init_db

@pytest.fixture
def client():
    # Setup test DB
    init_db()
    
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

def test_index(client):
    response = client.get("/")
    assert response.status_code == 200

def test_get_candidates_empty(client):
    response = client.get("/candidates")
    assert response.status_code == 200
    assert isinstance(response.json, list)

def test_analyze_all_no_data(client):
    response = client.post("/analyze-all", json={})
    assert response.status_code == 400
    assert "No data provided" in response.json["error"]

def test_jd_insights_no_data(client):
    response = client.post("/jd-insights", json={})
    assert response.status_code == 400

def test_jd_insights_valid(client):
    response = client.post("/jd-insights", json={"jd_text": "Need Python developer"})
    assert response.status_code == 200
    assert "role_type" in response.json
