#!/usr/bin/env python3
"""
Modifier directement x_model pour le transformer en Many2one
Sans le supprimer (car il est dans la vue)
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
        print("🔧 Modification directe de x_model → Many2one\n")
        
        # Connexion
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
        
        if not uid:
            print("❌ Authentification échouée")
            return
        
        print(f"✅ Connecté en tant que admin (UID: {uid})\n")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # 1. Trouver le champ x_model
        print("🔍 Recherche du champ x_model...")
        field_ids = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.model.fields', 'search',
            [[['name', '=', 'x_model'], ['model', '=', 'maintenance.equipment']]]
        )
        
        if not field_ids:
            print("❌ Champ x_model non trouvé")
            return
        
        field_id = field_ids[0]
        field_data = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.model.fields', 'read',
            [field_id],
            {'fields': ['ttype', 'relation', 'field_description']}
        )[0]
        
        print(f"   Trouvé: ID={field_id}")
        print(f"   Type actuel: {field_data['ttype']}")
        print(f"   Description: {field_data['field_description']}")
        
        if field_data['ttype'] == 'many2one':
            print(f"\n✅ x_model est déjà un Many2one !")
            if field_data.get('relation') == 'fleet.vehicle.model':
                print("   📌 Relation correcte: fleet.vehicle.model")
                return
        
        # 2. Vérifier module fleet
        print("\n🔍 Vérification du module fleet...")
        fleet_module = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.module.module', 'search_read',
            [[['name', '=', 'fleet']]],
            {'fields': ['state']}
        )
        
        if not fleet_module or fleet_module[0]['state'] != 'installed':
            print("   ⚠️  Module fleet non installé")
        else:
            print("   ✅ Module fleet installé")
        
        # 3. Modifier le champ
        print("\n📝 Modification du champ x_model...")
        
        try:
            models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'ir.model.fields', 'write',
                [[field_id], {
                    'ttype': 'many2one',
                    'relation': 'fleet.vehicle.model',
                    'help': 'Modèle de véhicule (marque + modèle)',
                }]
            )
            print("   ✅ Champ modifié avec succès !")
            print("   📌 Type: Many2one → fleet.vehicle.model")
        except Exception as e:
            print(f"   ❌ Erreur modification: {e}")
            print("\n💡 Alternative: utiliser x_brand pour la marque (texte)")
            print("   et créer un nouveau champ x_vehicle_model_id en Many2one")
            return
        
        # 4. Vérifier les modèles disponibles
        print("\n🔍 Modèles de véhicules disponibles:")
        try:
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
                print("\n💡 Créer des modèles dans: Fleet → Configuration → Modèles")
        except Exception as e:
            print(f"   ❌ Erreur lecture modèles: {e}")
        
        print("\n✅ Transformation terminée !")
        print("\n📍 Rafraîchis Odoo (Ctrl+R)")
        print("   Le champ 'Modèle' sera maintenant une liste déroulante")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
