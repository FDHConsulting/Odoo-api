"""
Pytest configuration for Odoo API tests
"""
import os
import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from dotenv import load_dotenv

# Load environment variables from workspace root
workspace_root = Path(__file__).parent.parent.parent.parent
env_file = workspace_root / ".env"
load_dotenv(env_file)


@pytest.fixture(scope="session")
def api_key():
    """Get API key from environment"""
    key = os.getenv("ODOO_ADMIN_API_KEY")
    if not key:
        pytest.skip("ODOO_ADMIN_API_KEY not set")
    return key


@pytest.fixture(scope="session")
def francis_api_key():
    """Get Francis API key from environment"""
    key = os.getenv("ODOO_FRANCIS_API_KEY")
    if not key:
        pytest.skip("ODOO_FRANCIS_API_KEY not set")
    return key


@pytest.fixture
def client():
    """Create FastAPI test client"""
    import sys
    import os
    # Add parent directory to path to import main
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    from main import app
    return TestClient(app=app)


@pytest.fixture(scope="session")
def auth_headers(api_key):
    """Create authorization headers"""
    return {"Authorization": f"Bearer {api_key}"}


@pytest.fixture(scope="session")
def francis_auth_headers(francis_api_key):
    """Create Francis authorization headers"""
    return {"Authorization": f"Bearer {francis_api_key}"}


@pytest.fixture
def test_task_data():
    """Sample task data for testing"""
    return {
        "name": "Test Task from Pytest",
        "description": "This is a test task created by automated tests",
        "priority": "1",
        "assigned_to": 8  # Francis
    }


@pytest.fixture
def test_user_data():
    """Sample user search data"""
    return {
        "name": "Francis",
        "login": "francis"
    }


@pytest.fixture
def test_contact_data():
    """Sample contact data for testing"""
    return {
        "name": "Test Contact Pytest",
        "email": "test.pytest@localia.test"
    }
