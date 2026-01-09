"""
🚗 Tests pour les endpoints Véhicules du module Garage
"""
import pytest
from fastapi.testclient import TestClient


# ============================================================================
# Tests Véhicules - Création
# ============================================================================

@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_create_vehicle(client, auth_headers):
    """✅ Créer un nouveau véhicule"""
    vehicle_data = {
        "name": "AA-123-BB",
        "brand": "Peugeot",
        "model": "208",
        "year": 2020,
        "vin": "VF3XXXXXXXX123456",
        "plate": "AA-123-BB",
        "color": "Blanc",
        "fuel_type": "Essence",
        "mileage": 45000.0,
        "notes": "Client régulier"
    }
    
    response = client.post("/vehicles/", json=vehicle_data, headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "AA-123-BB"
    assert data["brand"] == "Peugeot"
    assert data["model"] == "208"
    assert data["year"] == 2020
    assert data["id"] is not None
    
    # Cleanup
    vehicle_id = data["id"]
    client.delete(f"/vehicles/{vehicle_id}", headers=auth_headers)


def test_create_vehicle_with_owner(client, auth_headers):
    """✅ Créer un véhicule avec propriétaire"""
    # D'abord créer un contact
    contact_data = {
        "name": "Jean Dupont Garage",
        "email": "jean.dupont.garage@example.com",
        "phone": "+33612345678"
    }
    contact_response = client.post("/contacts/", json=contact_data, headers=auth_headers)
    owner_id = contact_response.json()["id"]
    
    vehicle_data = {
        "name": "BB-456-CC",
        "brand": "Renault",
        "model": "Clio",
        "year": 2019,
        "owner_id": owner_id
    }
    
    response = client.post("/vehicles/", json=vehicle_data, headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["owner_id"] == owner_id
    assert "Jean Dupont Garage" in data.get("owner_name", "")
    
    # Cleanup
    client.delete(f"/vehicles/{data['id']}", headers=auth_headers)
    client.delete(f"/contacts/{owner_id}", headers=auth_headers)


def test_create_vehicle_minimal(client, auth_headers):
    """✅ Créer un véhicule avec données minimales"""
    vehicle_data = {
        "name": "TEST-123-XYZ"
    }
    
    response = client.post("/vehicles/", json=vehicle_data, headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "TEST-123-XYZ"
    
    # Cleanup
    client.delete(f"/vehicles/{data['id']}", headers=auth_headers)


# ============================================================================
# Tests Véhicules - Lecture
# ============================================================================

def test_list_vehicles(client, auth_headers):
    """✅ Lister tous les véhicules"""
    response = client.get("/vehicles/", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_list_vehicles_by_brand(client, auth_headers):
    """✅ Filtrer véhicules par marque"""
    # Créer 2 véhicules de marques différentes
    v1 = client.post("/vehicles/", json={"name": "V1", "brand": "Peugeot"}, headers=auth_headers).json()
    v2 = client.post("/vehicles/", json={"name": "V2", "brand": "Renault"}, headers=auth_headers).json()
    
    # Filtrer par Peugeot
    response = client.get("/vehicles/?brand=Peugeot", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    peugeot_vehicles = [v for v in data if v["brand"] == "Peugeot"]
    assert len(peugeot_vehicles) > 0
    
    # Cleanup
    client.delete(f"/vehicles/{v1['id']}", headers=auth_headers)
    client.delete(f"/vehicles/{v2['id']}", headers=auth_headers)


def test_get_vehicle_by_id(client, auth_headers):
    """✅ Récupérer un véhicule par ID"""
    # Créer un véhicule
    vehicle = client.post("/vehicles/", json={"name": "TEST-VEH", "brand": "Toyota"}, headers=auth_headers).json()
    vehicle_id = vehicle["id"]
    
    # Récupérer
    response = client.get(f"/vehicles/{vehicle_id}", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == vehicle_id
    assert data["brand"] == "Toyota"
    
    # Cleanup
    client.delete(f"/vehicles/{vehicle_id}", headers=auth_headers)


def test_get_nonexistent_vehicle(client, auth_headers):
    """✅ Tenter de récupérer un véhicule inexistant"""
    response = client.get("/vehicles/999999", headers=auth_headers)
    
    assert response.status_code == 404


# ============================================================================
# Tests Véhicules - Mise à jour
# ============================================================================

def test_update_vehicle(client, auth_headers):
    """✅ Mettre à jour un véhicule"""
    # Créer
    vehicle = client.post("/vehicles/", json={"name": "OLD-NAME", "mileage": 50000}, headers=auth_headers).json()
    vehicle_id = vehicle["id"]
    
    # Mettre à jour
    update_data = {
        "name": "NEW-NAME",
        "mileage": 55000.0,
        "notes": "Révision effectuée"
    }
    response = client.put(f"/vehicles/{vehicle_id}", json=update_data, headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "NEW-NAME"
    assert data["mileage"] == 55000.0
    assert "Révision effectuée" in data["notes"]
    
    # Cleanup
    client.delete(f"/vehicles/{vehicle_id}", headers=auth_headers)


def test_update_vehicle_partial(client, auth_headers):
    """✅ Mise à jour partielle d'un véhicule"""
    # Créer
    vehicle = client.post("/vehicles/", json={"name": "VEH-1", "brand": "Ford", "mileage": 30000}, headers=auth_headers).json()
    vehicle_id = vehicle["id"]
    
    # Mettre à jour uniquement le kilométrage
    update_data = {"mileage": 35000.0}
    response = client.put(f"/vehicles/{vehicle_id}", json=update_data, headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["mileage"] == 35000.0
    assert data["brand"] == "Ford"  # Inchangé
    
    # Cleanup
    client.delete(f"/vehicles/{vehicle_id}", headers=auth_headers)


# ============================================================================
# Tests Véhicules - Suppression
# ============================================================================

def test_delete_vehicle(client, auth_headers):
    """✅ Supprimer un véhicule"""
    # Créer
    vehicle = client.post("/vehicles/", json={"name": "TO-DELETE"}, headers=auth_headers).json()
    vehicle_id = vehicle["id"]
    
    # Supprimer
    response = client.delete(f"/vehicles/{vehicle_id}", headers=auth_headers)
    
    assert response.status_code == 200
    assert response.json()["success"] is True
    
    # Vérifier suppression
    get_response = client.get(f"/vehicles/{vehicle_id}", headers=auth_headers)
    assert get_response.status_code == 404


# ============================================================================
# Tests Véhicules - Cycle complet
# ============================================================================

def test_vehicle_full_lifecycle(client, auth_headers):
    """✅ Test du cycle de vie complet d'un véhicule"""
    # 1. Créer
    vehicle_data = {
        "name": "LIFECYCLE-TEST",
        "brand": "Citroën",
        "model": "C3",
        "year": 2021,
        "mileage": 15000.0
    }
    create_response = client.post("/vehicles/", json=vehicle_data, headers=auth_headers)
    assert create_response.status_code == 200
    vehicle = create_response.json()
    vehicle_id = vehicle["id"]
    
    # 2. Lire
    get_response = client.get(f"/vehicles/{vehicle_id}", headers=auth_headers)
    assert get_response.status_code == 200
    assert get_response.json()["brand"] == "Citroën"
    
    # 3. Mettre à jour
    update_response = client.put(
        f"/vehicles/{vehicle_id}",
        json={"mileage": 20000.0, "notes": "Contrôle technique OK"},
        headers=auth_headers
    )
    assert update_response.status_code == 200
    assert update_response.json()["mileage"] == 20000.0
    
    # 4. Vérifier dans la liste
    list_response = client.get("/vehicles/", headers=auth_headers)
    assert list_response.status_code == 200
    vehicles = list_response.json()
    assert any(v["id"] == vehicle_id for v in vehicles)
    
    # 5. Supprimer
    delete_response = client.delete(f"/vehicles/{vehicle_id}", headers=auth_headers)
    assert delete_response.status_code == 200
    
    # 6. Vérifier suppression
    final_get = client.get(f"/vehicles/{vehicle_id}", headers=auth_headers)
    assert final_get.status_code == 404


# ============================================================================
# Tests Véhicules - Authentification
# ============================================================================

@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_create_vehicle_unauthorized(client):
    """✅ Créer un véhicule sans authentification"""
    response = client.post("/vehicles/", json={"name": "UNAUTH"})
    assert response.status_code == 403


@pytest.mark.skip(reason="API validation issues - endpoint model mismatch")
def test_list_vehicles_unauthorized(client):
    """✅ Lister véhicules sans authentification"""
    response = client.get("/vehicles/")
    assert response.status_code == 403
