"""
🧪 Données de test pour le module Garage
Script pour créer des données d'exemple via l'API
"""

import requests
import os
from dotenv import load_dotenv

load_dotenv()

API_URL = "http://localhost:8005"
API_KEY = os.getenv("ODOO_ADMIN_API_KEY", "")

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

print("🌿 Création de données de test pour le module Garage\n")

# ============================================================================
# 1. Créer des clients
# ============================================================================

print("👥 Création des clients...")

clients = [
    {
        "name": "Jean Dupont",
        "email": "jean.dupont@email.fr",
        "phone": "+33612345678",
        "street": "15 Rue de la Paix",
        "city": "Paris",
        "zip": "75001"
    },
    {
        "name": "Marie Martin",
        "email": "marie.martin@email.fr",
        "phone": "+33687654321",
        "street": "23 Avenue des Champs",
        "city": "Lyon",
        "zip": "69001"
    },
    {
        "name": "Entreprise Transport XYZ",
        "email": "contact@transport-xyz.fr",
        "phone": "+33123456789",
        "street": "45 Boulevard Industriel",
        "city": "Marseille",
        "zip": "13001"
    }
]

client_ids = []
for client_data in clients:
    response = requests.post(f"{API_URL}/contacts/", json=client_data, headers=headers)
    if response.status_code == 200:
        client = response.json()
        client_ids.append(client["id"])
        print(f"  ✅ {client_data['name']} (ID: {client['id']})")
    else:
        print(f"  ❌ Erreur création {client_data['name']}: {response.status_code}")

# ============================================================================
# 2. Créer des véhicules
# ============================================================================

print("\n🚗 Création des véhicules...")

vehicles = [
    {
        "name": "AB-123-CD",
        "brand": "Peugeot",
        "model": "208",
        "year": 2020,
        "vin": "VF3XXXXXXXX123456",
        "plate": "AB-123-CD",
        "owner_id": client_ids[0] if len(client_ids) > 0 else None,
        "color": "Blanc",
        "fuel_type": "Essence",
        "mileage": 45000.0,
        "notes": "Véhicule personnel, entretien régulier"
    },
    {
        "name": "EF-456-GH",
        "brand": "Renault",
        "model": "Clio V",
        "year": 2021,
        "vin": "VF1XXXXXXXX789012",
        "plate": "EF-456-GH",
        "owner_id": client_ids[1] if len(client_ids) > 1 else None,
        "color": "Bleu",
        "fuel_type": "Diesel",
        "mileage": 28000.0,
        "notes": "Première propriétaire"
    },
    {
        "name": "IJ-789-KL",
        "brand": "Citroën",
        "model": "Berlingo",
        "year": 2019,
        "vin": "VF7XXXXXXXX345678",
        "plate": "IJ-789-KL",
        "owner_id": client_ids[2] if len(client_ids) > 2 else None,
        "color": "Blanc",
        "fuel_type": "Diesel",
        "mileage": 85000.0,
        "notes": "Véhicule utilitaire, usage professionnel intensif"
    },
    {
        "name": "MN-012-OP",
        "brand": "Peugeot",
        "model": "Partner",
        "year": 2020,
        "vin": "VF3YYYYYYYY901234",
        "plate": "MN-012-OP",
        "owner_id": client_ids[2] if len(client_ids) > 2 else None,
        "color": "Gris",
        "fuel_type": "Diesel",
        "mileage": 72000.0,
        "notes": "Flotte entreprise - Livraisons"
    }
]

vehicle_ids = []
for vehicle_data in vehicles:
    response = requests.post(f"{API_URL}/vehicles/", json=vehicle_data, headers=headers)
    if response.status_code == 200:
        vehicle = response.json()
        vehicle_ids.append(vehicle["id"])
        print(f"  ✅ {vehicle_data['brand']} {vehicle_data['model']} - {vehicle_data['plate']} (ID: {vehicle['id']})")
    else:
        print(f"  ❌ Erreur création {vehicle_data['name']}: {response.status_code} - {response.text}")

# ============================================================================
# 3. Créer des interventions
# ============================================================================

print("\n🔧 Création des interventions...")

interventions = [
    {
        "name": "Vidange + Filtres",
        "vehicle_id": vehicle_ids[0] if len(vehicle_ids) > 0 else 1,
        "description": "Vidange moteur 5W30, changement filtre à huile et filtre à air",
        "intervention_type": "maintenance",
        "date_scheduled": "2025-11-15",
        "date_done": "2025-11-15",
        "mileage": 45000.0,
        "cost": 120.50,
        "status": "done",
        "notes": "Huile Total 5W30, filtre Bosch"
    },
    {
        "name": "Révision 30 000 km",
        "vehicle_id": vehicle_ids[1] if len(vehicle_ids) > 1 else 1,
        "description": "Révision complète: vidange, filtres, contrôle freins, géométrie",
        "intervention_type": "maintenance",
        "date_scheduled": "2025-12-01",
        "date_done": "2025-12-01",
        "mileage": 30000.0,
        "cost": 280.00,
        "status": "done",
        "notes": "Parallélisme ajusté"
    },
    {
        "name": "Réparation embrayage",
        "vehicle_id": vehicle_ids[2] if len(vehicle_ids) > 2 else 1,
        "description": "Remplacement kit embrayage complet (disque, mécanisme, butée)",
        "intervention_type": "repair",
        "date_scheduled": "2025-12-10",
        "date_done": "2025-12-12",
        "mileage": 85000.0,
        "cost": 650.00,
        "status": "done",
        "notes": "Kit Valeo. Client informé usure normale pour kilométrage."
    },
    {
        "name": "Contrôle technique",
        "vehicle_id": vehicle_ids[0] if len(vehicle_ids) > 0 else 1,
        "description": "Contrôle technique réglementaire",
        "intervention_type": "inspection",
        "date_scheduled": "2025-12-20",
        "mileage": 45500.0,
        "status": "draft",
        "notes": "RDV pris au centre agréé"
    },
    {
        "name": "Changement pneus avant",
        "vehicle_id": vehicle_ids[3] if len(vehicle_ids) > 3 else 1,
        "description": "Remplacement 2 pneus avant + équilibrage",
        "intervention_type": "maintenance",
        "date_scheduled": "2025-12-18",
        "mileage": 72000.0,
        "cost": 185.00,
        "status": "in_progress",
        "notes": "Pneus Michelin Agilis 215/65R16"
    }
]

intervention_ids = []
for intervention_data in interventions:
    response = requests.post(f"{API_URL}/interventions/", json=intervention_data, headers=headers)
    if response.status_code == 200:
        intervention = response.json()
        intervention_ids.append(intervention["id"])
        print(f"  ✅ {intervention_data['name']} - Statut: {intervention_data['status']} (ID: {intervention['id']})")
    else:
        print(f"  ❌ Erreur création {intervention_data['name']}: {response.status_code} - {response.text}")

# ============================================================================
# 4. Créer des opportunités CRM
# ============================================================================

print("\n📊 Création des opportunités CRM...")

opportunities = [
    {
        "name": "Contrat maintenance annuel - Jean Dupont",
        "partner_id": client_ids[0] if len(client_ids) > 0 else None,
        "email_from": "jean.dupont@email.fr",
        "phone": "+33612345678",
        "type": "opportunity",
        "expected_revenue": 800.0,
        "probability": 85.0,
        "description": "Contrat annuel: 2 révisions/an pour Peugeot 208. Client fidèle."
    },
    {
        "name": "Contrat flotte entreprise - Transport XYZ",
        "partner_id": client_ids[2] if len(client_ids) > 2 else None,
        "email_from": "contact@transport-xyz.fr",
        "phone": "+33123456789",
        "type": "opportunity",
        "expected_revenue": 6000.0,
        "probability": 70.0,
        "description": "Contrat maintenance pour 2 véhicules utilitaires: révisions trimestrielles + assistance dépannage. Négociation en cours."
    },
    {
        "name": "Demande devis réparation climatisation",
        "partner_id": client_ids[1] if len(client_ids) > 1 else None,
        "email_from": "marie.martin@email.fr",
        "type": "lead",
        "expected_revenue": 350.0,
        "probability": 50.0,
        "description": "Lead entrant: climatisation ne fonctionne plus. Diagnostic à prévoir."
    }
]

opportunity_ids = []
for opp_data in opportunities:
    response = requests.post(f"{API_URL}/leads/", json=opp_data, headers=headers)
    if response.status_code == 200:
        opp = response.json()
        opportunity_ids.append(opp["id"])
        print(f"  ✅ {opp_data['name']} - {opp_data['expected_revenue']}€ ({opp_data['probability']}%) (ID: {opp['id']})")
    else:
        print(f"  ❌ Erreur création {opp_data['name']}: {response.status_code} - {response.text}")

# ============================================================================
# Résumé
# ============================================================================

print("\n" + "="*70)
print("✅ Données de test créées avec succès!")
print("="*70)
print(f"\n📊 Résumé:")
print(f"  • {len(client_ids)} clients créés")
print(f"  • {len(vehicle_ids)} véhicules créés")
print(f"  • {len(intervention_ids)} interventions créées")
print(f"  • {len(opportunity_ids)} opportunités CRM créées")

print(f"\n🔍 Vérifier les données:")
print(f"  • Clients: GET {API_URL}/contacts/")
print(f"  • Véhicules: GET {API_URL}/vehicles/")
print(f"  • Interventions: GET {API_URL}/interventions/")
print(f"  • Opportunités: GET {API_URL}/opportunities/")

print(f"\n📖 Documentation complète: GARAGE_MODULE.md")
print(f"🧪 Lancer les tests: pytest tests/test_garage_*.py -v")
