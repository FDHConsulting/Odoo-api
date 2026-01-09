#!/usr/bin/env python3
"""
🚐 Backup de tous les véhicules Fleet existants
Sauvegarde avant migration API
"""

import xmlrpc.client
import os
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "odoo")
ODOO_ADMIN_API_KEY = os.getenv("ODOO_ADMIN_API_KEY", "")

print("🚐 Backup des véhicules Fleet Odoo\n")

try:
    # Connexion
    common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
    uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
    
    if not uid:
        print("❌ Échec authentification")
        exit(1)
    
    models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
    
    # Récupérer TOUS les véhicules Fleet
    print("📋 Récupération des véhicules...")
    vehicles = models.execute_kw(
        ODOO_DB, uid, ODOO_ADMIN_API_KEY,
        'fleet.vehicle', 'search_read',
        [[]],
        {'fields': [
            'id', 'name', 'license_plate', 'vin_sn', 'model_id', 
            'driver_id', 'color', 'fuel_type', 'odometer', 'model_year',
            'acquisition_date', 'seats', 'doors', 'transmission',
            'horsepower', 'power', 'co2', 'create_date', 'write_date'
        ]}
    )
    
    if not vehicles:
        print("ℹ️  Aucun véhicule Fleet trouvé (c'est normal si tu n'as pas encore encodé)")
    else:
        print(f"✅ {len(vehicles)} véhicule(s) trouvé(s)\n")
        
        # Afficher résumé
        for v in vehicles:
            model_name = v['model_id'][1] if v.get('model_id') else 'N/A'
            plate = v.get('license_plate') or 'N/A'
            driver_name = v['driver_id'][1] if v.get('driver_id') else 'N/A'
            print(f"  🚗 {v['name']} - {plate}")
            print(f"     Modèle: {model_name}")
            print(f"     Conducteur: {driver_name}")
            print(f"     Kilométrage: {v.get('odometer', 0)} km")
            print()
    
    # Sauvegarder
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"backup_fleet_vehicles_{timestamp}.json"
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(vehicles, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"💾 Backup sauvegardé: {filename}")
    print(f"📊 {len(vehicles)} véhicule(s) exporté(s)")
    
    print("\n" + "="*70)
    print("✅ Backup terminé!")
    print("="*70)
    
    if vehicles:
        print("\n⚠️  IMPORTANT:")
        print("   • Ce backup contient tes véhicules actuels (dont ta camionnette)")
        print("   • Les tests API ne toucheront PAS à ces véhicules")
        print("   • Seuls les véhicules créés par les tests seront supprimés")
        print(f"\n💡 Fichier de backup: {filename}")
    else:
        print("\n💡 Aucun véhicule à sauvegarder")
        print("   Tu peux encoder ta camionnette dans Odoo Fleet maintenant!")

except Exception as e:
    print(f"❌ Erreur: {e}")
    exit(1)
