#!/usr/bin/env python3
"""
🔧 Script d'initialisation des modèles Garage dans Odoo
Crée les modèles custom x_vehicle et x_intervention si nécessaire
"""

import os
import xmlrpc.client
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "odoo")
ODOO_ADMIN_API_KEY = os.getenv("ODOO_ADMIN_API_KEY", "")

print(f"🌿 Initialisation des modèles Garage dans Odoo")
print(f"📍 URL: {ODOO_URL}")
print(f"🗄️  DB: {ODOO_DB}")

# Connexion Odoo
try:
    common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
    uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
    
    if not uid:
        print("❌ Échec d'authentification Odoo")
        exit(1)
    
    print(f"✅ Connecté en tant que UID: {uid}")
    
    models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
    
    # ========================================================================
    # Vérifier si les modèles existent déjà
    # ========================================================================
    
    print("\n🔍 Vérification des modèles existants...")
    
    # Rechercher x_vehicle
    vehicle_model_ids = models.execute_kw(
        ODOO_DB, uid, ODOO_ADMIN_API_KEY,
        'ir.model', 'search',
        [[('model', '=', 'x_vehicle')]]
    )
    
    # Rechercher x_intervention
    intervention_model_ids = models.execute_kw(
        ODOO_DB, uid, ODOO_ADMIN_API_KEY,
        'ir.model', 'search',
        [[('model', '=', 'x_intervention')]]
    )
    
    if vehicle_model_ids:
        print("✅ Modèle x_vehicle existe déjà (ID: {})".format(vehicle_model_ids[0]))
    else:
        print("⚠️  Modèle x_vehicle n'existe pas")
    
    if intervention_model_ids:
        print("✅ Modèle x_intervention existe déjà (ID: {})".format(intervention_model_ids[0]))
    else:
        print("⚠️  Modèle x_intervention n'existe pas")
    
    # ========================================================================
    # Créer les modèles si nécessaire
    # ========================================================================
    
    if not vehicle_model_ids:
        print("\n🚗 Création du modèle x_vehicle...")
        
        # Note: La création de modèles custom via XML-RPC est complexe
        # Il est recommandé de créer les modèles via l'interface Odoo Studio
        # ou via un module Python Odoo dédié
        
        print("""
⚠️  IMPORTANT: Les modèles custom doivent être créés via Odoo Studio ou un module Odoo.

Pour créer les modèles manuellement dans Odoo:

1. **Via Odoo Studio (recommandé):**
   - Aller dans Apps → Studio
   - Créer un nouveau modèle "Véhicule" (x_vehicle)
   - Ajouter les champs:
     * x_brand (Char) - Marque
     * x_model (Char) - Modèle
     * x_year (Integer) - Année
     * x_vin (Char) - Numéro de châssis
     * x_plate (Char) - Plaque immatriculation
     * x_owner_id (Many2one → res.partner) - Propriétaire
     * x_color (Char) - Couleur
     * x_fuel_type (Selection) - Type carburant
     * x_mileage (Float) - Kilométrage
     * x_notes (Text) - Notes

2. **Créer modèle Intervention (x_intervention):**
   - Créer un nouveau modèle "Intervention" (x_intervention)
   - Ajouter les champs:
     * x_vehicle_id (Many2one → x_vehicle) - Véhicule
     * x_description (Text) - Description
     * x_intervention_type (Selection: repair/maintenance/inspection)
     * x_date_scheduled (Date) - Date prévue
     * x_date_done (Date) - Date réalisée
     * x_technician_id (Many2one → res.users) - Technicien
     * x_mileage (Float) - Kilométrage
     * x_cost (Float) - Coût
     * x_status (Selection: draft/in_progress/done/cancelled)
     * x_notes (Text) - Notes techniques

3. **Alternative: Module Python Odoo**
   - Créer un module Odoo avec __manifest__.py et models.py
   - Installer le module via Apps

Une fois les modèles créés dans Odoo, l'API sera fonctionnelle!
""")
    
    # ========================================================================
    # Tester l'accès aux modèles
    # ========================================================================
    
    print("\n🧪 Test d'accès aux modèles...")
    
    if vehicle_model_ids:
        # Compter les véhicules
        vehicle_count = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'x_vehicle', 'search_count',
            [[]]
        )
        print(f"✅ Modèle x_vehicle accessible - {vehicle_count} véhicule(s) enregistré(s)")
    
    if intervention_model_ids:
        # Compter les interventions
        intervention_count = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'x_intervention', 'search_count',
            [[]]
        )
        print(f"✅ Modèle x_intervention accessible - {intervention_count} intervention(s) enregistrée(s)")
    
    # ========================================================================
    # Vérifier le module CRM
    # ========================================================================
    
    print("\n📊 Vérification du module CRM...")
    
    crm_module = models.execute_kw(
        ODOO_DB, uid, ODOO_ADMIN_API_KEY,
        'ir.module.module', 'search_read',
        [[('name', '=', 'crm')]],
        {'fields': ['name', 'state'], 'limit': 1}
    )
    
    if crm_module and crm_module[0]['state'] == 'installed':
        print("✅ Module CRM installé et actif")
        
        # Compter les opportunités
        lead_count = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'crm.lead', 'search_count',
            [[('type', '=', 'opportunity')]]
        )
        print(f"   → {lead_count} opportunité(s) CRM")
    else:
        print("⚠️  Module CRM non installé - Les endpoints CRM ne fonctionneront pas")
        print("   Installer via: Apps → CRM")
    
    print("\n" + "="*70)
    print("✅ Initialisation terminée!")
    print("="*70)
    
    if not vehicle_model_ids or not intervention_model_ids:
        print("\n⚠️  Action requise: Créer les modèles custom dans Odoo (voir instructions ci-dessus)")
    else:
        print("\n🚀 Tous les modèles sont prêts! Vous pouvez utiliser l'API Garage.")
        print(f"\n📖 Documentation: GARAGE_MODULE.md")
        print(f"🧪 Tests: pytest tests/test_garage_*.py")

except Exception as e:
    print(f"❌ Erreur: {e}")
    exit(1)
