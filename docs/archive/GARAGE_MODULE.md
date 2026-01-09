# 🚗 Module Garage - Documentation API

## Vue d'ensemble

Le module Garage étend l'API Odoo avec des fonctionnalités complètes de gestion de garage automobile :
- **Véhicules** : CRUD complet pour la gestion du parc automobile (via `maintenance.equipment`)
- **Interventions** : Suivi des réparations, maintenances et inspections (via `maintenance.request`)
- **CRM Opportunités** : Pipeline de vente et suivi des contrats

## 🏗️ Architecture

### Modèles Odoo Standards + Champs Personnalisés

Le module utilise les modèles standards d'Odoo Maintenance enrichis avec des champs custom :

```
maintenance.equipment   # Équipements = Véhicules clients (avec champs custom x_*)
maintenance.request     # Demandes maintenance = Interventions (avec champs custom x_*)
crm.lead               # Opportunités CRM (modèle standard)
```

### Champs personnalisés véhicules (maintenance.equipment)

Champs ajoutés pour transformer equipment en gestion véhicules garage :
- `x_license_plate` → Plaque d'immatriculation
- `x_vin` → Numéro de châssis (VIN)
- `x_brand` → Marque du véhicule
- `x_model` → Modèle
- `x_year` → Année
- `x_color` → Couleur
- `x_fuel_type` → Type de carburant (Essence, Diesel, Électrique, Hybride, GPL)
- `x_mileage` → Kilométrage actuel
- `x_owner_id` → Propriétaire (relation vers `res.partner`)
- `x_notes` → Notes

### Champs personnalisés interventions (maintenance.request)

Champs ajoutés pour tracking garage :
- `x_mileage_at_intervention` → Kilométrage lors de l'intervention
- `x_cost` → Coût de l'intervention
- `x_parts_description` → Pièces utilisées

## 📋 Endpoints Véhicules

### POST /vehicles/
Créer un nouveau véhicule

**Request Body:**
```json
{
  "name": "AB-123-CD",
  "brand": "Peugeot",
  "model": "208",
  "year": 2020,
  "vin": "VF3XXXXXXXX123456",
  "plate": "AB-123-CD",
  "owner_id": 7,
  "color": "Blanc",
  "fuel_type": "Essence",
  "mileage": 45000.0,
  "notes": "Client régulier depuis 2018"
}
```

**Response:** `VehicleResponse` (200)

### GET /vehicles/
Lister tous les véhicules

**Query Parameters:**
- `owner_id` (int) : Filtrer par propriétaire
- `brand` (str) : Filtrer par marque
- `limit` (int) : Limite de résultats (max 1000, défaut 100)

**Response:** `List[VehicleResponse]` (200)

### GET /vehicles/{vehicle_id}
Récupérer un véhicule par ID

**Response:** `VehicleResponse` (200) ou 404

### PUT /vehicles/{vehicle_id}
Mettre à jour un véhicule

**Request Body:** `VehicleUpdate` (tous champs optionnels)

**Response:** `VehicleResponse` (200)

### DELETE /vehicles/{vehicle_id}
Supprimer un véhicule

**Response:** `{"success": true, "message": "..."}` (200)

## 🔧 Endpoints Interventions

### POST /interventions/
Créer une nouvelle intervention

**Request Body:**
```json
{
  "name": "Vidange + Filtres",
  "vehicle_id": 42,
  "description": "Vidange moteur, changement filtre à huile et filtre à air",
  "intervention_type": "maintenance",
  "date_scheduled": "2025-12-20",
  "date_done": "2025-12-20",
  "technician_id": 2,
  "mileage": 60000.0,
  "cost": 120.50,
  "status": "done",
  "notes": "Huile 5W30 utilisée"
}
```

**Types d'intervention (maintenance_type):**
- `preventive` : Maintenance préventive (révisions, entretiens planifiés)
- `corrective` : Maintenance corrective (réparations, pannes)

**Statuts (stages):**
- `New Request` : Nouvelle demande
- `In Progress` : En cours
- `Repaired` : Terminé
- `Scrap` : À mettre au rebut

**Response:** `InterventionResponse` (200)

### GET /interventions/
Lister toutes les interventions

**Query Parameters:**
- `vehicle_id` (int) : Filtrer par véhicule
- `status` (str) : Filtrer par statut
- `technician_id` (int) : Filtrer par technicien
- `limit` (int) : Limite de résultats (max 1000, défaut 100)

**Response:** `List[InterventionResponse]` (200)

### GET /interventions/{intervention_id}
Récupérer une intervention par ID

**Response:** `InterventionResponse` (200) ou 404

### PUT /interventions/{intervention_id}
Mettre à jour une intervention

**Request Body:** `InterventionUpdate` (tous champs optionnels)

**Response:** `InterventionResponse` (200)

### DELETE /interventions/{intervention_id}
Supprimer une intervention

**Response:** `{"success": true, "message": "..."}` (200)

## 📊 Endpoints CRM Opportunités

### POST /leads/
Créer une nouvelle opportunité

**Request Body:**
```json
{
  "name": "Contrat maintenance flotte",
  "partner_id": 15,
  "email_from": "contact@entreprise.fr",
  "phone": "+33123456789",
  "type": "opportunity",
  "expected_revenue": 5000.0,
  "probability": 60.0,
  "description": "Contrat annuel pour 5 véhicules"
}
```

**Types:**
- `lead` : Prospect non qualifié
- `opportunity` : Opportunité qualifiée

**Response:** `LeadResponse` (200)

### GET /opportunities/
Lister toutes les opportunités

**Query Parameters:**
- `stage` (str) : Filtrer par étape
- `partner_id` (int) : Filtrer par client
- `type` (str) : `lead` ou `opportunity` (défaut: `opportunity`)
- `limit` (int) : Limite de résultats

**Response:** `List[LeadResponse]` (200)

### GET /opportunities/{opportunity_id}
Récupérer une opportunité par ID

**Response:** `LeadResponse` (200) ou 404

### GET /leads/
Lister tous les leads (voir documentation existante)

## 🔐 Authentification

Tous les endpoints nécessitent une authentification Bearer token :

```bash
Authorization: Bearer <ODOO_API_KEY>
```

Clés API configurées dans `.env` :
- `ODOO_ADMIN_API_KEY`
- `ODOO_FRANCIS_API_KEY`

## 📝 Modèles Pydantic

### VehicleResponse
```python
{
  "id": int,
  "name": str,
  "brand": str | None,
  "model": str | None,
  "year": int | None,
  "vin": str | None,
  "plate": str | None,
  "owner_id": int | None,
  "owner_name": str | None,
  "color": str | None,
  "fuel_type": str | None,
  "mileage": float | None,
  "notes": str | None,
  "create_date": str | None,
  "write_date": str | None
}
```

### InterventionResponse
```python
{
  "id": int,
  "name": str,
  "vehicle_id": int,
  "vehicle_name": str | None,
  "description": str | None,
  "intervention_type": str | None,
  "date_scheduled": str | None,  # Format: YYYY-MM-DD
  "date_done": str | None,
  "technician_id": int | None,
  "technician_name": str | None,
  "mileage": float | None,
  "cost": float | None,
  "status": str | None,
  "notes": str | None,
  "create_date": str | None,
  "write_date": str | None
}
```

### LeadResponse
```python
{
  "id": int,
  "name": str,
  "partner_id": int | None,
  "partner_name": str | None,
  "email_from": str | None,
  "phone": str | None,
  "type": str | None,  # "lead" ou "opportunity"
  "expected_revenue": float | None,
  "probability": float | None,
  "stage_id": int | None,
  "stage_name": str | None,
  "user_id": int | None,
  "description": str | None,
  "create_date": str | None,
  "write_date": str | None
}
```

## 🎯 Cas d'usage

### 1. Enregistrer un nouveau client avec véhicule

```bash
# 1. Créer le contact client
POST /contacts/
{
  "name": "Jean Dupont",
  "email": "jean.dupont@email.fr",
  "phone": "+33612345678"
}
# → Response: {"id": 42, ...}

# 2. Créer son véhicule
POST /vehicles/
{
  "name": "AB-123-CD",
  "brand": "Peugeot",
  "model": "208",
  "owner_id": 42
}
```

### 2. Planifier une intervention

```bash
# 1. Rechercher le véhicule
GET /vehicles/?plate=AB-123-CD

# 2. Créer l'intervention (avec kilométrage et coût)
POST /interventions/
{
  "name": "Révision 30 000 km",
  "vehicle_id": 15,
  "intervention_type": "preventive",
  "date_scheduled": "2025-12-20",
  "mileage": 30000,
  "cost": 250.00,
  "notes": "Vidange + filtres"
}
```

### 3. Suivre l'intervention

```bash
# Mettre à jour avec date de fin et coût final
PUT /interventions/23
{
  "date_done": "2025-12-20",
  "cost": 275.00,
  "mileage": 30150,
  "notes": "Révision complète + nettoyage filtre air + liquide de refroidissement"
}

# Note: Le changement de statut se fait via l'interface Odoo (stages)
```

### 4. Pipeline CRM - Opportunité contrat

```bash
# 1. Lead initial
POST /leads/
{
  "name": "Demande devis flotte",
  "email_from": "entreprise@email.com",
  "type": "lead"
}

# 2. Qualification → Créer contact
POST /contacts/
{
  "name": "Entreprise Transport XYZ",
  "email": "entreprise@email.com"
}

# 3. Conversion en opportunité
POST /leads/
{
  "name": "Contrat maintenance 10 véhicules",
  "partner_id": 50,
  "type": "opportunity",
  "expected_revenue": 8000.0,
  "probability": 70.0
}
```

## 🧪 Tests

Tests complets disponibles dans :
- `tests/test_garage_vehicles.py` : 20 tests véhicules
- `tests/test_garage_interventions.py` : 24 tests interventions
- `tests/test_garage_crm.py` : 16 tests CRM

Exécution :
```bash
cd /home/francis/Documents/localia-workspace/localia/services/odoo-api
bash run_tests.sh
```

## 🚀 Démarrage rapide

1. **Installer les modules Odoo requis** : Maintenance
2. **Ajouter les champs personnalisés** :
   ```bash
   cd /home/francis/Documents/localia-workspace/localia/services/odoo-api
   python3 add_vehicle_fields_to_equipment.py
   ```
3. **Redémarrer Odoo** pour charger les nouveaux champs
4. **Vérifier les clés API** dans `.env`
5. **Démarrer l'API** : `uvicorn main:app --reload --port 8005`
6. **Documentation interactive** : http://localhost:8005/docs

## 📊 Statistiques

Module complet avec :
- **10 endpoints** véhicules (CRUD complet sur `maintenance.equipment`)
- **10 endpoints** interventions (CRUD complet sur `maintenance.request`)
- **4 endpoints** CRM améliorés
- **13 champs personnalisés** ajoutés (10 véhicules + 3 interventions)
- **Support complet** des relations Odoo (Many2one, etc.)
- **Validators Pydantic** pour compatibilité Odoo (False→None)

## 🔧 Configuration requise

### Variables d'environnement

```env
ODOO_URL=http://localhost:8069
ODOO_DB=odoo
ODOO_ADMIN_API_KEY=your_admin_key
API_PORT=8005
```

### Modules Odoo requis

- `base` : Modèles de base (res.partner, res.users)
- `maintenance` : Module Maintenance (equipment + request)
- `crm` : Module CRM pour opportunités

### Champs personnalisés

Exécuter `add_vehicle_fields_to_equipment.py` pour créer automatiquement :
- 10 champs sur `maintenance.equipment` (véhicules)
- 3 champs sur `maintenance.request` (interventions)

## 📈 Roadmap

- [ ] Endpoint statistiques garage (CA, interventions/mois, etc.)
- [ ] Gestion stock pièces détachées
- [ ] Planning techniciens
- [ ] Facturation automatique
- [ ] Historique complet véhicule (toutes interventions)
- [ ] Alertes révisions (basées sur kilométrage/date)
- [ ] Export PDF devis/factures
- [ ] SMS/Email notifications clients
