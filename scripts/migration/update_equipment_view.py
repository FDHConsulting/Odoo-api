#!/usr/bin/env python3
"""
Modifier la vue equipment.form pour ajouter l'onglet véhicule
"""
import os
import xmlrpc.client
from dotenv import load_dotenv

load_dotenv()

ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "odoo")
ODOO_ADMIN_API_KEY = os.getenv("ODOO_ADMIN_API_KEY")

# XML à ajouter avant </notebook>
VEHICLE_TAB_XML = """
            <page string="🚗 Informations Véhicule" name="vehicle_info">
                <group>
                    <group string="Identification">
                        <field name="x_license_plate" placeholder="AA-123-BB"/>
                        <field name="x_vin" placeholder="VF1XXXXXXXXXXXXXXX"/>
                        <field name="x_brand" placeholder="Peugeot"/>
                        <field name="x_model" placeholder="308"/>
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

def main():
    try:
        print("🔧 Modification de la vue maintenance.equipment\n")
        
        # Connexion
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
        
        if not uid:
            print("❌ Authentification échouée")
            return
        
        print(f"✅ Connecté en tant que admin (UID: {uid})\n")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Trouver la vue equipment.form (maintenance.hr_equipment_view_form)
        view_ids = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.ui.view', 'search',
            [[['name', '=', 'equipment.form'], ['model', '=', 'maintenance.equipment']]]
        )
        
        if not view_ids:
            print("❌ Vue equipment.form non trouvée")
            return
        
        view_id = view_ids[0]
        print(f"✅ Vue trouvée (ID: {view_id})\n")
        
        # Lire l'architecture actuelle
        view_data = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.ui.view', 'read',
            [view_id],
            {'fields': ['arch_db', 'name']}
        )[0]
        
        current_arch = view_data['arch_db']
        
        # Vérifier si déjà modifié
        if 'vehicle_info' in current_arch or 'x_license_plate' in current_arch:
            print("⚠️  La vue contient déjà les champs véhicule")
            print("   Si tu veux réinitialiser, supprime la vue héritée manuellement\n")
            return
        
        # Créer une vue héritée au lieu de modifier directement
        print("📝 Création d'une vue héritée pour ajouter l'onglet véhicule...\n")
        
        inherited_view = {
            'name': 'maintenance.equipment.form.vehicle',
            'model': 'maintenance.equipment',
            'inherit_id': view_id,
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
        
        print(f"✅ Vue héritée créée (ID: {new_view_id})")
        print(f"\n💡 L'onglet '🚗 Informations Véhicule' a été ajouté !")
        print(f"\n📍 Va dans Odoo:")
        print(f"   Maintenance → Équipements → Ouvrir un véhicule")
        print(f"   Tu devrais voir le nouvel onglet avec tous les champs\n")
        
        # Vérifier que les champs existent
        print("🔍 Vérification des champs disponibles:")
        equipment_fields = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'maintenance.equipment', 'fields_get',
            [],
            {'attributes': ['string', 'type']}
        )
        
        vehicle_fields = [
            'x_license_plate', 'x_vin', 'x_brand', 'x_model', 'x_year',
            'x_color', 'x_fuel_type', 'x_mileage', 'x_owner_id', 'x_notes'
        ]
        
        missing = []
        for field in vehicle_fields:
            if field in equipment_fields:
                print(f"   ✅ {field}: {equipment_fields[field]['string']}")
            else:
                print(f"   ❌ {field}: MANQUANT")
                missing.append(field)
        
        if missing:
            print(f"\n⚠️  Il manque {len(missing)} champs. Exécute d'abord:")
            print(f"   python3 add_vehicle_fields_to_equipment.py")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
