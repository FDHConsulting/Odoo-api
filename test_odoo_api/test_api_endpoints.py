"""
Test basic API endpoints (health, docs, etc.)
"""
import pytest


def test_health_check(client):
    """Test health endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "service" in data
    assert "timestamp" in data
    assert "odoo_url" in data


def test_openapi_json(client):
    """Test OpenAPI JSON endpoint"""
    response = client.get("/openapi.json")
    assert response.status_code == 200
    data = response.json()
    assert "openapi" in data
    assert "info" in data
    assert "paths" in data


def test_docs_endpoint(client):
    """Test Swagger UI docs endpoint"""
    response = client.get("/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_unauthorized_access(client):
    """Test that endpoints require authentication"""
    response = client.get("/todos/")
    assert response.status_code == 401
    assert "Authorization header missing" in response.json()["detail"]


def test_invalid_bearer_format(client):
    """Test invalid bearer token format"""
    response = client.get(
        "/todos/",
        headers={"Authorization": "InvalidFormat"}
    )
    assert response.status_code == 401
    assert "Invalid format" in response.json()["detail"]


def test_invalid_api_key(client):
    """Test invalid API key"""
    response = client.get(
        "/todos/",
        headers={"Authorization": "Bearer invalid_key_12345"}
    )
    assert response.status_code == 401
    assert "Invalid API key" in response.json()["detail"]
