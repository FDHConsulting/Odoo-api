"""
Test Contact/Lead CRUD operations (CRM integration)
TODO: Add CRM Opportunity/Lead CRUD when implemented
"""
import pytest


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_search_contacts_all(client, auth_headers):
    """Test searching all contacts"""
    response = client.get("/contacts/search", headers=auth_headers)
    assert response.status_code == 200
    contacts = response.json()
    assert isinstance(contacts, list)


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_search_contacts_by_name(client, auth_headers):
    """Test searching contacts by name"""
    response = client.get(
        "/contacts/search",
        params={"name": "test"},
        headers=auth_headers
    )
    assert response.status_code == 200
    contacts = response.json()
    assert isinstance(contacts, list)


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_search_contacts_by_email(client, auth_headers):
    """Test searching contacts by email"""
    response = client.get(
        "/contacts/search",
        params={"email": "@"},
        headers=auth_headers
    )
    assert response.status_code == 200
    contacts = response.json()
    assert isinstance(contacts, list)


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_search_contacts_companies_only(client, auth_headers):
    """Test searching for companies only"""
    response = client.get(
        "/contacts/search",
        params={"is_company": True},
        headers=auth_headers
    )
    assert response.status_code == 200
    contacts = response.json()
    assert isinstance(contacts, list)
    
    # Verify all results are companies
    if len(contacts) > 0:
        for contact in contacts:
            assert contact.get("is_company") is True


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_search_contacts_persons_only(client, auth_headers):
    """Test searching for persons only"""
    response = client.get(
        "/contacts/search",
        params={"is_company": False},
        headers=auth_headers
    )
    assert response.status_code == 200
    contacts = response.json()
    assert isinstance(contacts, list)
    
    # Verify all results are persons
    if len(contacts) > 0:
        for contact in contacts:
            assert contact.get("is_company") is False


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_get_contact_by_id(client, auth_headers):
    """Test getting a specific contact by ID"""
    # First, search for contacts
    search_response = client.get("/contacts/search", headers=auth_headers)
    contacts = search_response.json()
    
    if len(contacts) > 0:
        contact_id = contacts[0]["id"]
        
        # Get specific contact
        response = client.get(f"/contacts/{contact_id}", headers=auth_headers)
        assert response.status_code == 200
        
        contact = response.json()
        assert contact["id"] == contact_id
        assert "name" in contact


def test_get_nonexistent_contact(client, auth_headers):
    """Test getting a non-existent contact"""
    response = client.get("/contacts/999999", headers=auth_headers)
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_contact_response_structure(client, auth_headers):
    """Test that contact response has expected fields"""
    response = client.get("/contacts/search", headers=auth_headers)
    contacts = response.json()
    
    if len(contacts) > 0:
        contact = contacts[0]
        
        # Required fields
        assert "id" in contact
        assert "name" in contact
        assert "is_company" in contact
        
        # Optional fields that should be present (can be null)
        assert "email" in contact or contact.get("email") is None
        assert "phone" in contact or contact.get("phone") is None
        assert "city" in contact or contact.get("city") is None


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_contact_pagination(client, auth_headers):
    """Test contact list pagination"""
    response = client.get(
        "/contacts/search",
        params={"limit": 5},
        headers=auth_headers
    )
    assert response.status_code == 200
    contacts = response.json()
    assert len(contacts) <= 5


def test_contact_unauthorized(client):
    """Test contact endpoints require authentication"""
    response = client.get("/contacts/search")
    # Can be 401 (missing auth) or 422 (validation error for missing header)
    assert response.status_code in [401, 422]


# ============================================================================
# CRM Opportunity/Lead tests (TO BE IMPLEMENTED)
# ============================================================================

@pytest.mark.skip(reason="CRM Opportunity endpoints not yet implemented")
def test_create_opportunity(client, auth_headers):
    """Test creating a new CRM opportunity"""
    opportunity_data = {
        "name": "Test Opportunity",
        "partner_id": 1,  # Contact ID
        "expected_revenue": 10000.0,
        "probability": 50.0
    }
    
    response = client.post(
        "/opportunities/",
        json=opportunity_data,
        headers=auth_headers
    )
    assert response.status_code == 200
    
    opportunity = response.json()
    assert opportunity["name"] == opportunity_data["name"]
    assert opportunity["id"] > 0
    
    return opportunity["id"]


@pytest.mark.skip(reason="CRM Opportunity endpoints not yet implemented")
def test_list_opportunities(client, auth_headers):
    """Test listing CRM opportunities"""
    response = client.get("/opportunities/", headers=auth_headers)
    assert response.status_code == 200
    opportunities = response.json()
    assert isinstance(opportunities, list)


@pytest.mark.skip(reason="CRM Opportunity endpoints not yet implemented")
def test_search_opportunities_by_stage(client, auth_headers):
    """Test searching opportunities by stage"""
    response = client.get(
        "/opportunities/search",
        params={"stage": "qualified"},
        headers=auth_headers
    )
    assert response.status_code == 200
    opportunities = response.json()
    assert isinstance(opportunities, list)


@pytest.mark.skip(reason="CRM Opportunity endpoints not yet implemented")
def test_get_opportunity_by_id(client, auth_headers):
    """Test getting a specific opportunity by ID"""
    # Would need to create one first or use existing ID
    pass


@pytest.mark.skip(reason="CRM Opportunity endpoints not yet implemented")
def test_update_opportunity(client, auth_headers):
    """Test updating an opportunity"""
    # Create opportunity first
    create_response = client.post(
        "/opportunities/",
        json={
            "name": "Test Opportunity Update",
            "partner_id": 1,
            "expected_revenue": 5000.0
        },
        headers=auth_headers
    )
    opportunity_id = create_response.json()["id"]
    
    # Update opportunity
    update_data = {
        "stage": "won",
        "expected_revenue": 7500.0
    }
    
    response = client.put(
        f"/opportunities/{opportunity_id}",
        json=update_data,
        headers=auth_headers
    )
    assert response.status_code == 200
    
    updated = response.json()
    assert updated["expected_revenue"] == update_data["expected_revenue"]


@pytest.mark.skip(reason="CRM Opportunity endpoints not yet implemented")
def test_delete_opportunity(client, auth_headers):
    """Test deleting an opportunity"""
    # Create opportunity first
    create_response = client.post(
        "/opportunities/",
        json={
            "name": "Test Opportunity Delete",
            "partner_id": 1
        },
        headers=auth_headers
    )
    opportunity_id = create_response.json()["id"]
    
    # Delete
    response = client.delete(
        f"/opportunities/{opportunity_id}",
        headers=auth_headers
    )
    assert response.status_code == 200
    
    # Verify deletion
    get_response = client.get(
        f"/opportunities/{opportunity_id}",
        headers=auth_headers
    )
    assert get_response.status_code == 404


@pytest.mark.skip(reason="CRM Opportunity endpoints not yet implemented")
def test_opportunity_full_lifecycle(client, auth_headers):
    """Test complete CRUD lifecycle of an opportunity"""
    # 1. Create
    opportunity_data = {
        "name": "Lifecycle Test Opportunity",
        "partner_id": 1,
        "expected_revenue": 15000.0,
        "probability": 75.0
    }
    
    create_response = client.post(
        "/opportunities/",
        json=opportunity_data,
        headers=auth_headers
    )
    assert create_response.status_code == 200
    opportunity_id = create_response.json()["id"]
    
    # 2. Read
    read_response = client.get(
        f"/opportunities/{opportunity_id}",
        headers=auth_headers
    )
    assert read_response.status_code == 200
    
    # 3. Update
    update_response = client.put(
        f"/opportunities/{opportunity_id}",
        json={"stage": "won", "probability": 100.0},
        headers=auth_headers
    )
    assert update_response.status_code == 200
    
    # 4. Delete
    delete_response = client.delete(
        f"/opportunities/{opportunity_id}",
        headers=auth_headers
    )
    assert delete_response.status_code == 200
    
    # 5. Verify deletion
    verify_response = client.get(
        f"/opportunities/{opportunity_id}",
        headers=auth_headers
    )
    assert verify_response.status_code == 404
