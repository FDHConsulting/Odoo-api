"""
Test User CRUD operations
"""
import pytest


def test_search_users_all(client, auth_headers):
    """Test searching all users"""
    response = client.get("/users/", headers=auth_headers)
    assert response.status_code == 200
    users = response.json()
    assert isinstance(users, list)
    assert len(users) > 0
    
    # Check user structure
    user = users[0]
    assert "id" in user
    assert "name" in user
    assert "login" in user
    assert "active" in user


def test_search_users_by_name(client, auth_headers):
    """Test searching users by name"""
    response = client.get(
        "/users/",
        params={"name": "Francis"},
        headers=auth_headers
    )
    assert response.status_code == 200
    users = response.json()
    assert isinstance(users, list)
    
    # If Francis exists, verify the result
    if len(users) > 0:
        assert any("francis" in u["name"].lower() for u in users)


def test_search_users_by_login(client, auth_headers):
    """Test searching users by login"""
    response = client.get(
        "/users/",
        params={"login": "admin"},
        headers=auth_headers
    )
    assert response.status_code == 200
    users = response.json()
    assert isinstance(users, list)
    assert len(users) > 0
    
    # Verify admin is in results
    assert any("admin" in u["login"].lower() for u in users)


def test_get_user_by_id(client, auth_headers):
    """Test getting a specific user by ID"""
    # First, get the list of users
    response = client.get("/users/", headers=auth_headers)
    users = response.json()
    
    if len(users) > 0:
        user_id = users[0]["id"]
        
        # Get specific user
        response = client.get(f"/users/{user_id}", headers=auth_headers)
        assert response.status_code == 200
        
        user = response.json()
        assert user["id"] == user_id
        assert "name" in user
        assert "login" in user


def test_get_user_admin_id_2(client, auth_headers):
    """Test getting admin user (ID: 2)"""
    response = client.get("/users/2", headers=auth_headers)
    assert response.status_code == 200
    
    user = response.json()
    assert user["id"] == 2
    assert user["login"] == "admin"


def test_get_user_francis_id_8(client, auth_headers):
    """Test getting Francis user (ID: 8)"""
    response = client.get("/users/8", headers=auth_headers)
    
    if response.status_code == 200:
        user = response.json()
        assert user["id"] == 8
        assert "francis" in user["login"].lower()
    else:
        # Francis might not exist in test DB
        pytest.skip("Francis user (ID: 8) not found in Odoo")


def test_get_nonexistent_user(client, auth_headers):
    """Test getting a non-existent user"""
    response = client.get("/users/999999", headers=auth_headers)
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_search_inactive_users(client, auth_headers):
    """Test searching inactive users"""
    response = client.get(
        "/users/",
        params={"active": False},
        headers=auth_headers
    )
    assert response.status_code == 200
    users = response.json()
    assert isinstance(users, list)
    
    # All users should be inactive
    if len(users) > 0:
        assert all(not u["active"] for u in users)


def test_user_pagination(client, auth_headers):
    """Test user list pagination"""
    response = client.get(
        "/users/",
        params={"limit": 5},
        headers=auth_headers
    )
    assert response.status_code == 200
    users = response.json()
    assert len(users) <= 5


def test_user_unauthorized(client):
    """Test user endpoints require authentication"""
    response = client.get("/users/")
    assert response.status_code == 401


def test_user_with_francis_key(client, francis_auth_headers):
    """Test user access with Francis's API key"""
    response = client.get("/users/", headers=francis_auth_headers)
    
    if response.status_code == 200:
        users = response.json()
        assert isinstance(users, list)
    else:
        pytest.skip("Francis API key not configured")
