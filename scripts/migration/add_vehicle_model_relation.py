#!/usr/bin/env python3
"""
Créer x_vehicle_model_id (Many2one vers fleet.vehicle.model)
Et garder x_model comme fallback texte
"""
import os
import xmlrpc.client
from dotenv import load_dotenv

load_dotenv()

ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "odoo")
ODOO_ADMIN_API_KEY = os.getenv("ODOO_ADMIN_API_KEY")

def main():
    try:
        print("🔧 Création de x_vehicle_model_id (Many2one)\n")
        
        # Connexion
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
        
        if not uid:
            print("❌ Authentification échouée")
            return
        
        print(f"✅ Connecté en tant que admin (UID: {uid})\n")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # 1. Vérifier si le champ existe déjà
        print("🔍 Vérification du champ x_vehicle_model_id...")
        existing = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.model.fields', 'search',
            [[['name', '=', 'x_vehicle_model_id'], ['model', '=', 'maintenance.equipment']]]
        )
        
        if existing:
            print("   ✅ Le champ existe déjà !")
            return
        
        # 2. Trouver le model_id
        model_ids = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.model', 'search',
            [[['model', '=', 'maintenance.equipment']]]
        )
        
        if not model_ids:
            print("❌ Modèle maintenance.equipment non trouvé")
            return
        
        # 3. Créer le champ
        print("\n📝 Création du champ x_vehicle_model_id...")
        
        field_data = {
            'name': 'x_vehicle_model_id',
            'field_description': 'Modèle véhicule',
            'model_id': model_ids[0],
            'ttype': 'many2one',
            'relation': 'fleet.vehicle.model',
            'state': 'manual',
            'help': 'Modèle de véhicule (marque + modèle) - Relation vers fleet.vehicle.model',
        }
        
        field_id = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.model.fields', 'create',
            [field_data]
        )
        
        print(f"   ✅ Champ créé (ID: {field_id})")
        print("   📌 Type: Many2one → fleet.vehicle.model")
        
        # 4. Mettre à jour la vue equipment.form
        print("\n📝 Mise à jour de la vue equipment.form...")
        
        view_ids = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.ui.view', 'search',
            [[['name', '=', 'equipment.form'], ['model', '=', 'maintenance.equipment']]]
        )
        
        if not view_ids:
            print("   ❌ Vue equipment.form non trouvée")
            return
        
        view_id = view_ids[0]
        view_data = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.ui.view', 'read',
            [view_id],
            {'fields': ['arch_db']}
        )[0]
        
        arch = view_data['arch_db']
        
        # Remplacer x_model par x_vehicle_model_id
        if 'x_model' in arch:
            new_arch = arch.replace(
                '<field name="x_model"',
                '<field name="x_vehicle_model_id"'
            )
            
            models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'ir.ui.view', 'write',
                [[view_id], {'arch_db': new_arch}]
            )
            print(f"   ✅ Vue mise à jour (ID: {view_id})")
        else:
            print("   ⏭️  x_model non trouvé dans la vue")
        
        # 5. Vérifier les modèles disponibles
        print("\n🔍 Modèles de véhicules disponibles:")
        vehicle_models = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'fleet.vehicle.model', 'search_read',
            [],
            {'fields': ['name', 'brand_id'], 'limit': 10}
        )
        
        if vehicle_models:
            print(f"   ✅ {len(vehicle_models)} modèle(s):")
            for vm in vehicle_models:
                brand = vm['brand_id'][1] if vm['brand_id'] else 'Sans marque'
                print(f"      - {brand} {vm['name']}")
        else:
            print("   ⚠️  Aucun modèle trouvé")
            print("\n💡 Créer des modèles dans:")
            print("   Fleet → Configuration → Modèles de véhicules")
            print("   Fleet → Configuration → Marques de véhicules")
        
        print("\n✅ Terminé !")
        print("\n📍 Rafraîchis Odoo (Ctrl+R ou F5)")
        print("   Le champ 'Modèle véhicule' sera une liste déroulante")
        print("\n💡 Structure finale:")
        print("   - x_brand: Marque (texte libre)")
        print("   - x_model: Modèle (texte libre - fallback)")
        print("   - x_vehicle_model_id: Modèle véhicule (Many2one → fleet.vehicle.model)")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
