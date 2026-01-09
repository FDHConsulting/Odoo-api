#!/usr/bin/env python3
"""
Transformer x_model en relation Many2one vers fleet.vehicle.model
Pour avoir une liste déroulante des modèles de véhicules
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
        print("🔧 Transformation de x_model en relation Many2one\n")
        
        # Connexion
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
        
        if not uid:
            print("❌ Authentification échouée")
            return
        
        print(f"✅ Connecté en tant que admin (UID: {uid})\n")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # 1. Trouver le champ x_model existant
        print("🔍 Recherche du champ x_model existant...")
        field_ids = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.model.fields', 'search',
            [[['name', '=', 'x_model'], ['model', '=', 'maintenance.equipment']]]
        )
        
        if field_ids:
            field_data = models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'ir.model.fields', 'read',
                [field_ids[0]],
                {'fields': ['ttype', 'relation']}
            )[0]
            
            print(f"   Trouvé: ID={field_ids[0]}, type={field_data['ttype']}")
            
            # Si c'est déjà une relation, pas besoin de modifier
            if field_data['ttype'] == 'many2one' and field_data.get('relation') == 'fleet.vehicle.model':
                print("   ✅ x_model est déjà une relation vers fleet.vehicle.model !")
                return
            
            # Trouver et supprimer la vue héritée qui contient x_model
            print("   🔍 Recherche de la vue héritée contenant x_model...")
            inherited_views = models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'ir.ui.view', 'search',
                [[['name', '=', 'maintenance.equipment.form.vehicle'], ['model', '=', 'maintenance.equipment']]]
            )
            
            if inherited_views:
                print(f"   🗑️  Suppression de la vue héritée (ID: {inherited_views[0]})...")
                models.execute_kw(
                    ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                    'ir.ui.view', 'unlink',
                    [inherited_views]
                )
                print("   ✅ Vue héritée supprimée")
            
            # Supprimer l'ancien champ
            print("   🗑️  Suppression de l'ancien champ x_model (char)...")
            models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'ir.model.fields', 'unlink',
                [field_ids]
            )
            print("   ✅ Ancien champ supprimé")
        
        # 2. Vérifier que le module fleet est installé
        print("\n🔍 Vérification du module fleet...")
        fleet_module = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.module.module', 'search_read',
            [[['name', '=', 'fleet']]],
            {'fields': ['state']}
        )
        
        if not fleet_module or fleet_module[0]['state'] != 'installed':
            print("   ⚠️  Le module fleet n'est pas installé !")
            print("   📦 Installation du module fleet...")
            
            module_ids = models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'ir.module.module', 'search',
                [[['name', '=', 'fleet']]]
            )
            
            if module_ids:
                models.execute_kw(
                    ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                    'ir.module.module', 'button_immediate_install',
                    [module_ids]
                )
                print("   ✅ Module fleet installé")
        else:
            print("   ✅ Module fleet déjà installé")
        
        # 3. Trouver le model_id pour maintenance.equipment
        print("\n🔍 Recherche du modèle maintenance.equipment...")
        model_ids = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.model', 'search',
            [[['model', '=', 'maintenance.equipment']]]
        )
        
        if not model_ids:
            print("   ❌ Modèle maintenance.equipment non trouvé")
            return
        
        model_id = model_ids[0]
        print(f"   ✅ Trouvé (ID: {model_id})")
        
        # 4. Créer le nouveau champ x_model en Many2one
        print("\n📝 Création du nouveau champ x_model (Many2one)...")
        
        new_field = {
            'name': 'x_model',
            'field_description': 'Modèle véhicule',
            'model_id': model_id,
            'ttype': 'many2one',
            'relation': 'fleet.vehicle.model',
            'state': 'manual',
            'help': 'Modèle de véhicule (marque + modèle)',
        }
        
        field_id = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.model.fields', 'create',
            [new_field]
        )
        
        print(f"   ✅ Nouveau champ x_model créé (ID: {field_id})")
        print(f"   📌 Type: Many2one → fleet.vehicle.model")
        
        # 5. Recréer la vue héritée avec le nouveau champ
        print("\n📝 Recréation de la vue héritée avec x_model en Many2one...")
        
        # Trouver la vue parent equipment.form
        parent_view_ids = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.ui.view', 'search',
            [[['name', '=', 'equipment.form'], ['model', '=', 'maintenance.equipment']]]
        )
        
        if not parent_view_ids:
            print("   ❌ Vue parent equipment.form non trouvée")
            return
        
        VEHICLE_TAB_XML = """
            <page string="🚗 Informations Véhicule" name="vehicle_info">
                <group>
                    <group string="Identification">
                        <field name="x_license_plate" placeholder="AA-123-BB"/>
                        <field name="x_vin" placeholder="VF1XXXXXXXXXXXXXXX"/>
                        <field name="x_brand" placeholder="Peugeot"/>
                        <field name="x_model" placeholder="Sélectionner un modèle" options="{'no_create': False}"/>
                        <field name="x_year"/>
                    </group>
                    <group string="Caractéristiques">
                        <field name="x_color" placeholder="Noir"/>
                        <field name="x_fuel_type"/>
                        <field name="x_mileage" widget="float" string="Kilométrage (km)"/>
                        <field name="x_owner_id" placeholder="Sélectionner un client"/>
                    </group>
                </group>
                <group string="Notes">
                    <field name="x_notes" nolabel="1" placeholder="Notes supplémentaires sur le véhicule..."/>
                </group>
            </page>"""
        
        inherited_view = {
            'name': 'maintenance.equipment.form.vehicle',
            'model': 'maintenance.equipment',
            'inherit_id': parent_view_ids[0],
            'arch': f'''<?xml version="1.0"?>
<xpath expr="//notebook" position="inside">
{VEHICLE_TAB_XML}
</xpath>''',
            'active': True,
        }
        
        new_view_id = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.ui.view', 'create',
            [inherited_view]
        )
        
        print(f"   ✅ Vue héritée recréée (ID: {new_view_id})")
        
        # 6. Vérifier les modèles disponibles dans fleet
        print("\n🔍 Vérification des modèles de véhicules disponibles...")
        vehicle_models = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'fleet.vehicle.model', 'search_read',
            [],
            {'fields': ['name', 'brand_id'], 'limit': 5}
        )
        
        if vehicle_models:
            print(f"   ✅ {len(vehicle_models)} modèle(s) trouvé(s) (exemple):")
            for vm in vehicle_models:
                brand = vm['brand_id'][1] if vm['brand_id'] else 'Sans marque'
                print(f"      - {brand} {vm['name']}")
        else:
            print("   ⚠️  Aucun modèle de véhicule trouvé")
            print("   💡 Tu peux en créer dans: Fleet → Configuration → Modèles")
        
        print("\n✅ Transformation terminée !")
        print("\n📍 Maintenant dans Odoo:")
        print("   1. Rafraîchis la page (Ctrl+R)")
        print("   2. Va dans Maintenance → Équipements")
        print("   3. Le champ 'Modèle véhicule' sera une liste déroulante")
        print("   4. Si besoin, crée des modèles dans Fleet → Configuration → Modèles")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
