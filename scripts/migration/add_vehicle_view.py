#!/usr/bin/env python3
"""
Ajouter les champs custom à la vue formulaire maintenance.equipment
"""
import os
import xmlrpc.client
from dotenv import load_dotenv

load_dotenv()

ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "odoo")
ODOO_ADMIN_API_KEY = os.getenv("ODOO_ADMIN_API_KEY")

# XML pour ajouter les champs à la vue
VIEW_ARCH = """<?xml version="1.0"?>
<data>
    <record id="maintenance_equipment_view_form_garage" model="ir.ui.view">
        <field name="name">maintenance.equipment.form.garage</field>
        <field name="model">maintenance.equipment</field>
        <field name="inherit_id" ref="maintenance.hr_equipment_view_form"/>
        <field name="arch" type="xml">
            <xpath expr="//notebook" position="inside">
                <page string="Informations Véhicule" name="vehicle_info">
                    <group>
                        <group string="Identification">
                            <field name="x_license_plate"/>
                            <field name="x_vin"/>
                            <field name="x_brand"/>
                            <field name="x_model"/>
                            <field name="x_year"/>
                        </group>
                        <group string="Caractéristiques">
                            <field name="x_color"/>
                            <field name="x_fuel_type"/>
                            <field name="x_mileage"/>
                            <field name="x_owner_id"/>
                        </group>
                    </group>
                    <group string="Notes">
                        <field name="x_notes" nolabel="1"/>
                    </group>
                </page>
            </xpath>
        </field>
    </record>
</data>
"""

try:
    print("📝 Ajout des champs véhicule à la vue formulaire...\n")
    
    # Connexion
    common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
    uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
    
    if not uid:
        print("❌ Authentification échouée")
        exit(1)
    
    print(f"✅ Connecté (UID: {uid})")
    
    models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
    
    # Créer la vue
    print("\n🎨 Création de la vue personnalisée...")
    
    # Vérifier si la vue existe déjà
    existing_view = models.execute_kw(
        ODOO_DB, uid, ODOO_ADMIN_API_KEY,
        'ir.ui.view', 'search',
        [[['name', '=', 'maintenance.equipment.form.garage']]]
    )
    
    if existing_view:
        print("   ⏭️  Vue déjà existante, mise à jour...")
        models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.ui.view', 'write',
            [existing_view, {'arch': VIEW_ARCH}]
        )
        print("   ✅ Vue mise à jour")
    else:
        print("   ✨ Création de la nouvelle vue...")
        
        # Trouver l'ID de la vue parent
        parent_view = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.ui.view', 'search',
            [[['name', '=', 'maintenance.equipment.form'], ['model', '=', 'maintenance.equipment']]]
        )
        
        if not parent_view:
            print("   ❌ Vue parent non trouvée")
            print("   💡 Les champs sont quand même créés, ils apparaîtront automatiquement en bas du formulaire")
            exit(0)
        
        view_data = {
            'name': 'maintenance.equipment.form.garage',
            'model': 'maintenance.equipment',
            'inherit_id': parent_view[0],
            'arch': VIEW_ARCH,
            'priority': 99
        }
        
        view_id = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.ui.view', 'create',
            [view_data]
        )
        
        print(f"   ✅ Vue créée (ID: {view_id})")
    
    print("\n" + "="*60)
    print("✅ Terminé !")
    print("\n💡 Maintenant dans Odoo:")
    print("   1. Rafraîchis la page (Ctrl+F5)")
    print("   2. Va dans: Maintenance → Équipements")
    print("   3. Ouvre un équipement")
    print("   4. Tu devrais voir un onglet 'Informations Véhicule'")
    print("="*60)
    
except Exception as e:
    print(f"❌ Erreur: {e}")
    import traceback
    traceback.print_exc()
