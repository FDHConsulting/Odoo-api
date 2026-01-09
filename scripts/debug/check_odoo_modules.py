#!/usr/bin/env python3
"""
🔧 Vérification des modules Odoo Fleet et Maintenance
Vérifie que les modules sont installés et accessibles
"""

import os
import xmlrpc.client
from dotenv import load_dotenv

load_dotenv()

ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "odoo")
ODOO_ADMIN_API_KEY = os.getenv("ODOO_ADMIN_API_KEY", "")

print("🌿 Vérification des modules Odoo pour Garage\n")
print(f"📍 URL: {ODOO_URL}")
print(f"🗄️  DB: {ODOO_DB}\n")

try:
    common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
    uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
    
    if not uid:
        print("❌ Échec d'authentification Odoo")
        exit(1)
    
    print(f"✅ Connecté en tant que UID: {uid}\n")
    
    models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
    
    # ========================================================================
    # Vérifier les modules installés
    # ========================================================================
    
    print("📦 Vérification des modules installés...\n")
    
    modules_to_check = [
        ('fleet', 'Fleet Management (Parc automobile)'),
        ('maintenance', 'Maintenance (Réparations)'),
        ('crm', 'CRM'),
    ]
    
    installed_modules = {}
    
    for module_name, description in modules_to_check:
        module = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.module.module', 'search_read',
            [[('name', '=', module_name)]],
            {'fields': ['name', 'state'], 'limit': 1}
        )
        
        if module and module[0]['state'] == 'installed':
            print(f"✅ {description} (module: {module_name})")
            installed_modules[module_name] = True
        else:
            print(f"❌ {description} (module: {module_name}) - NON INSTALLÉ")
            installed_modules[module_name] = False
    
    print("\n" + "="*70)
    
    # ========================================================================
    # Tester l'accès aux modèles
    # ========================================================================
    
    if installed_modules.get('fleet'):
        print("\n🚗 Test d'accès au modèle fleet.vehicle...")
        try:
            vehicle_count = models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'fleet.vehicle', 'search_count',
                [[]]
            )
            print(f"✅ Modèle fleet.vehicle accessible - {vehicle_count} véhicule(s)")
            
            # Lister les champs disponibles
            fields = models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'fleet.vehicle', 'fields_get',
                [],
                {'attributes': ['string', 'type']}
            )
            print(f"   📋 Champs disponibles: {len(fields)}")
            print(f"   → Principaux: license_plate, model_id, driver_id, odometer")
            
        except Exception as e:
            print(f"❌ Erreur accès fleet.vehicle: {e}")
    
    if installed_modules.get('maintenance'):
        print("\n🔧 Test d'accès au modèle maintenance.request...")
        try:
            maintenance_count = models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'maintenance.request', 'search_count',
                [[]]
            )
            print(f"✅ Modèle maintenance.request accessible - {maintenance_count} demande(s)")
            
            # Lister les champs disponibles
            fields = models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'maintenance.request', 'fields_get',
                [],
                {'attributes': ['string', 'type']}
            )
            print(f"   📋 Champs disponibles: {len(fields)}")
            print(f"   → Principaux: name, equipment_id, maintenance_type, schedule_date")
            
        except Exception as e:
            print(f"❌ Erreur accès maintenance.request: {e}")
    
    if installed_modules.get('crm'):
        print("\n📊 Test d'accès au modèle crm.lead...")
        try:
            lead_count = models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'crm.lead', 'search_count',
                [[('type', '=', 'opportunity')]]
            )
            print(f"✅ Modèle crm.lead accessible - {lead_count} opportunité(s)")
            
        except Exception as e:
            print(f"❌ Erreur accès crm.lead: {e}")
    
    # ========================================================================
    # Recommandations
    # ========================================================================
    
    print("\n" + "="*70)
    print("📝 RECOMMANDATIONS\n")
    
    if not installed_modules.get('fleet'):
        print("⚠️  Module Fleet manquant:")
        print("   → Aller dans Apps → Rechercher 'Fleet' → Installer")
        print("   → Permet la gestion du parc automobile\n")
    
    if not installed_modules.get('maintenance'):
        print("⚠️  Module Maintenance manquant:")
        print("   → Aller dans Apps → Rechercher 'Maintenance' → Installer")
        print("   → Permet la gestion des réparations\n")
    
    if installed_modules.get('fleet') and installed_modules.get('maintenance'):
        print("✅ Tous les modules requis sont installés!")
        print("\n🎯 PROCHAINES ÉTAPES:")
        print("   1. Adapter l'API pour utiliser fleet.vehicle au lieu de x_vehicle")
        print("   2. Adapter l'API pour utiliser maintenance.request au lieu de x_intervention")
        print("   3. Démarrer l'API: uvicorn main:app --reload --port 8005")
        print("   4. Tester: curl http://localhost:8005/vehicles/")
        
        print("\n💡 MAPPING DES MODÈLES:")
        print("   x_vehicle → fleet.vehicle")
        print("   x_intervention → maintenance.request")
        print("   crm.lead → crm.lead (inchangé)")

except Exception as e:
    print(f"❌ Erreur: {e}")
    exit(1)
