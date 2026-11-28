"""
API-level integration tests using FastAPI TestClient.
App is imported inside test functions to avoid collection-time blocking.
"""
import pytest


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from backend.main import app
    with TestClient(app) as c:
        yield c


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "workspace_dir" in data


def test_create_project_validation_error(client):
    # Prompt too short
    payload = {
        "name": "Invalid",
        "prompt": "short",
        "template": "fastapi-starter",
    }
    response = client.post("/api/v1/projects", json=payload)
    assert response.status_code == 422  # Pydantic validation error


def test_create_project_unsupported_template(client):
    payload = {
        "name": "Invalid Template Project",
        "prompt": "Build an application with valid prompt length",
        "template": "unsupported-template-xyz",
    }
    response = client.post("/api/v1/projects", json=payload)
    assert response.status_code == 400
    assert "not supported" in response.json()["detail"]


def test_create_project_accepted_and_retrievable(client):
    payload = {
        "name": "API Test Project",
        "prompt": "Create an automated task manager with REST API and CRUD operations",
        "template": "fastapi-starter",
        "auto_repair": True,
    }
    response = client.post("/api/v1/projects", json=payload)
    assert response.status_code == 202
    data = response.json()
    project_id = data["project_id"]
    assert project_id.startswith("proj_")

    # Fetch project details
    detail_res = client.get(f"/api/v1/projects/{project_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["name"] == "API Test Project"
    assert detail["project_id"] == project_id


def test_get_nonexistent_project_returns_404(client):
    response = client.get("/api/v1/projects/proj_nonexistent_1234")
    assert response.status_code == 404


def test_system_metrics_endpoint(client):
    response = client.get("/api/v1/runs/metrics")
    assert response.status_code == 200
    metrics = response.json()
    assert "total_projects" in metrics
    assert "success_rate" in metrics
