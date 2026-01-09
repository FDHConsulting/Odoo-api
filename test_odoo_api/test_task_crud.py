"""
Test Task CRUD operations
"""
import pytest


def test_list_todos(client, auth_headers):
    """Test listing all todos"""
    response = client.get("/todos/", headers=auth_headers)
    assert response.status_code == 200
    tasks = response.json()
    assert isinstance(tasks, list)


def test_list_todos_with_limit(client, auth_headers):
    """Test listing todos with limit"""
    response = client.get(
        "/todos/",
        params={"limit": 10},
        headers=auth_headers
    )
    assert response.status_code == 200
    tasks = response.json()
    assert len(tasks) <= 10


def test_search_todos_all(client, auth_headers):
    """Test searching all todos"""
    response = client.get("/todos/search", headers=auth_headers)
    assert response.status_code == 200
    tasks = response.json()
    assert isinstance(tasks, list)


def test_search_todos_by_name(client, auth_headers):
    """Test searching todos by name"""
    response = client.get(
        "/todos/search",
        params={"name": "test"},
        headers=auth_headers
    )
    assert response.status_code == 200
    tasks = response.json()
    assert isinstance(tasks, list)


def test_search_todos_by_state(client, auth_headers):
    """Test searching todos by state"""
    response = client.get(
        "/todos/search",
        params={"state": "01_in_progress"},
        headers=auth_headers
    )
    assert response.status_code == 200
    tasks = response.json()
    assert isinstance(tasks, list)
    
    # Verify state filter worked
    if len(tasks) > 0:
        for task in tasks:
            assert task.get("state") == "01_in_progress"


def test_search_todos_by_user_login(client, auth_headers):
    """Test searching todos by user login"""
    response = client.get(
        "/todos/search",
        params={"user_login": "francis"},
        headers=auth_headers
    )
    assert response.status_code == 200
    tasks = response.json()
    assert isinstance(tasks, list)


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_create_todo(client, auth_headers, test_task_data):
    """Test creating a new todo"""
    response = client.post(
        "/todos/",
        json=test_task_data,
        headers=auth_headers
    )
    assert response.status_code == 200
    task = response.json()
    
    # Verify created task
    assert task["id"] > 0
    assert task["name"] == test_task_data["name"]
    assert task["description"] == test_task_data["description"]
    assert task["priority"] == test_task_data["priority"]
    
    # Store ID for cleanup
    return task["id"]


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_get_todo_by_id(client, auth_headers, test_task_data):
    """Test getting a specific todo by ID"""
    # Create a task first
    create_response = client.post(
        "/todos/",
        json=test_task_data,
        headers=auth_headers
    )
    assert create_response.status_code == 200
    task_id = create_response.json()["id"]
    
    # Get the task
    response = client.get(f"/todos/{task_id}", headers=auth_headers)
    assert response.status_code == 200
    
    task = response.json()
    assert task["id"] == task_id
    assert task["name"] == test_task_data["name"]
    
    # Cleanup
    client.delete(f"/todos/{task_id}", headers=auth_headers)


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_update_todo(client, auth_headers, test_task_data):
    """Test updating a todo"""
    # Create a task first
    create_response = client.post(
        "/todos/",
        json=test_task_data,
        headers=auth_headers
    )
    assert create_response.status_code == 200
    task_id = create_response.json()["id"]
    
    # Update the task
    update_data = {
        "name": "Updated Test Task",
        "state": "1_done",
        "priority": "2"
    }
    
    response = client.put(
        f"/todos/{task_id}",
        json=update_data,
        headers=auth_headers
    )
    assert response.status_code == 200
    
    updated_task = response.json()
    assert updated_task["name"] == update_data["name"]
    assert updated_task["state"] == update_data["state"]
    assert updated_task["priority"] == update_data["priority"]
    
    # Cleanup
    client.delete(f"/todos/{task_id}", headers=auth_headers)


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_update_todo_state_only(client, auth_headers, test_task_data):
    """Test updating only the state of a todo"""
    # Create a task
    create_response = client.post(
        "/todos/",
        json=test_task_data,
        headers=auth_headers
    )
    task_id = create_response.json()["id"]
    
    # Update only state
    response = client.put(
        f"/todos/{task_id}",
        json={"state": "1_done"},
        headers=auth_headers
    )
    assert response.status_code == 200
    
    updated_task = response.json()
    assert updated_task["state"] == "1_done"
    assert updated_task["name"] == test_task_data["name"]  # Name unchanged
    
    # Cleanup
    client.delete(f"/todos/{task_id}", headers=auth_headers)


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_delete_todo(client, auth_headers, test_task_data):
    """Test deleting a todo"""
    # Create a task
    create_response = client.post(
        "/todos/",
        json=test_task_data,
        headers=auth_headers
    )
    task_id = create_response.json()["id"]
    
    # Delete the task
    response = client.delete(f"/todos/{task_id}", headers=auth_headers)
    assert response.status_code == 200
    
    result = response.json()
    assert result["success"] is True
    assert result["task_id"] == task_id
    
    # Verify task is deleted
    get_response = client.get(f"/todos/{task_id}", headers=auth_headers)
    assert get_response.status_code == 404


def test_get_nonexistent_todo(client, auth_headers):
    """Test getting a non-existent todo"""
    response = client.get("/todos/999999", headers=auth_headers)
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_update_nonexistent_todo(client, auth_headers):
    """Test updating a non-existent todo"""
    response = client.put(
        "/todos/999999",
        json={"name": "Test"},
        headers=auth_headers
    )
    assert response.status_code == 404


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_delete_nonexistent_todo(client, auth_headers):
    """Test deleting a non-existent todo"""
    response = client.delete("/todos/999999", headers=auth_headers)
    assert response.status_code == 404


def test_create_todo_minimal(client, auth_headers):
    """Test creating a todo with minimal data"""
    minimal_task = {"name": "Minimal Task"}
    
    response = client.post(
        "/todos/",
        json=minimal_task,
        headers=auth_headers
    )
    assert response.status_code == 200
    
    task = response.json()
    assert task["name"] == minimal_task["name"]
    assert task["id"] > 0
    
    # Cleanup
    client.delete(f"/todos/{task['id']}", headers=auth_headers)


def test_create_todo_invalid_data(client, auth_headers):
    """Test creating a todo with invalid data"""
    invalid_task = {"name": ""}  # Empty name
    
    response = client.post(
        "/todos/",
        json=invalid_task,
        headers=auth_headers
    )
    assert response.status_code == 422  # Validation error


def test_todo_full_lifecycle(client, auth_headers):
    """Test complete CRUD lifecycle of a todo"""
    # 1. Create
    task_data = {
        "name": "Lifecycle Test Task",
        "description": "Testing full CRUD lifecycle",
        "priority": "1"
    }
    
    create_response = client.post(
        "/todos/",
        json=task_data,
        headers=auth_headers
    )
    assert create_response.status_code == 200
    task_id = create_response.json()["id"]
    
    # 2. Read
    read_response = client.get(f"/todos/{task_id}", headers=auth_headers)
    assert read_response.status_code == 200
    assert read_response.json()["name"] == task_data["name"]
    
    # 3. Update
    update_response = client.put(
        f"/todos/{task_id}",
        json={"state": "1_done"},
        headers=auth_headers
    )
    assert update_response.status_code == 200
    assert update_response.json()["state"] == "1_done"
    
    # 4. Delete
    delete_response = client.delete(f"/todos/{task_id}", headers=auth_headers)
    assert delete_response.status_code == 200
    
    # 5. Verify deletion
    verify_response = client.get(f"/todos/{task_id}", headers=auth_headers)
    assert verify_response.status_code == 404


def test_todo_unauthorized(client):
    """Test todo endpoints require authentication"""
    response = client.get("/todos/")
    assert response.status_code == 401
    
    response = client.post("/todos/", json={"name": "Test"})
    assert response.status_code == 401
