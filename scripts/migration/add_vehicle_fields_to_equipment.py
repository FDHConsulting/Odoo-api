#!/usr/bin/env python3
"""
Ajouter des champs personnalisés véhicule à maintenance.equipment
Pour transformer equipment en gestion véhicules garage
"""
import os
import xmlrpc.client
from dotenv import load_dotenv

load_dotenv()

ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "odoo")
ODOO_ADMIN_API_KEY = os.getenv("ODOO_ADMIN_API_KEY")

# Champs à ajouter pour véhicules garage
VEHICLE_FIELDS = [
    {
        'name': 'x_license_plate',
        'field_description': 'Plaque d\'immatriculation',
        'model': 'maintenance.equipment',
        'ttype': 'char',
        'size': 20,
        'index': True,
    },
    {
        'name': 'x_vin',
        'field_description': 'Numéro de châssis (VIN)',
        'model': 'maintenance.equipment',
        'ttype': 'char',
        'size': 17,
    },
    {
        'name': 'x_brand',
        'field_description': 'Marque',
        'model': 'maintenance.equipment',
        'ttype': 'char',
        'size': 50,
    },
    {
        'name': 'x_model',
        'field_description': 'Modèle',
        'model': 'maintenance.equipment',
        'ttype': 'char',
        'size': 50,
    },
    {
        'name': 'x_year',
        'field_description': 'Année',
        'model': 'maintenance.equipment',
        'ttype': 'integer',
    },
    {
        'name': 'x_color',
        'field_description': 'Couleur',
        'model': 'maintenance.equipment',
        'ttype': 'char',
        'size': 30,
    },
    {
        'name': 'x_fuel_type',
        'field_description': 'Type de carburant',
        'model': 'maintenance.equipment',
        'ttype': 'selection',
        'selection': "[('gasoline','Essence'),('diesel','Diesel'),('electric','Électrique'),('hybrid','Hybride'),('lpg','GPL')]",
    },
    {
        'name': 'x_mileage',
        'field_description': 'Kilométrage',
        'model': 'maintenance.equipment',
        'ttype': 'float',
        'help': 'Kilométrage actuel du véhicule',
    },
    {
        'name': 'x_owner_id',
        'field_description': 'Propriétaire',
        'model': 'maintenance.equipment',
        'ttype': 'many2one',
        'relation': 'res.partner',
        'help': 'Client propriétaire du véhicule',
    },
    {
        'name': 'x_notes',
        'field_description': 'Notes',
        'model': 'maintenance.equipment',
        'ttype': 'text',
    },
]

# Champs supplémentaires pour maintenance.request
MAINTENANCE_FIELDS = [
    {
        'name': 'x_mileage_at_intervention',
        'field_description': 'Kilométrage intervention',
        'model': 'maintenance.request',
        'ttype': 'float',
        'help': 'Kilométrage lors de l\'intervention',
    },
    {
        'name': 'x_cost',
        'field_description': 'Coût',
        'model': 'maintenance.request',
        'ttype': 'float',
        'help': 'Coût de l\'intervention',
    },
    {
        'name': 'x_parts_description',
        'field_description': 'Pièces utilisées',
        'model': 'maintenance.request',
        'ttype': 'text',
    },
]

def create_custom_field(models, uid, password, field_data):
    """Créer un champ personnalisé dans Odoo"""
    try:
        # Vérifier si le champ existe déjà
        existing = models.execute_kw(
            ODOO_DB, uid, password,
            'ir.model.fields', 'search',
            [[['name', '=', field_data['name']], ['model', '=', field_data['model']]]]
        )
        
        if existing:
            print(f"  ⏭️  {field_data['name']} existe déjà")
            return existing[0]
        
        # Trouver le model_id
        model_ids = models.execute_kw(
            ODOO_DB, uid, password,
            'ir.model', 'search',
            [[['model', '=', field_data['model']]]]
        )
        
        if not model_ids:
            print(f"  ❌ Modèle {field_data['model']} non trouvé")
            return None
        
        # Préparer les données du champ
        field_values = {
            'name': field_data['name'],
            'field_description': field_data['field_description'],
            'model_id': model_ids[0],
            'ttype': field_data['ttype'],
            'state': 'manual',  # Champ custom
        }
        
        # Ajouter les attributs optionnels
        for attr in ['size', 'relation', 'help', 'index', 'selection']:
            if attr in field_data:
                field_values[attr] = field_data[attr]
        
        # Créer le champ
        field_id = models.execute_kw(
            ODOO_DB, uid, password,
            'ir.model.fields', 'create',
            [field_values]
        )
        
        print(f"  ✅ {field_data['name']} créé (ID: {field_id})")
        return field_id
        
    except Exception as e:
        print(f"  ❌ Erreur création {field_data['name']}: {e}")
        return None

def main():
    try:
        print("🔧 Ajout de champs véhicules à maintenance.equipment\n")
        
        # Connexion
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
        
        if not uid:
            print("❌ Authentification échouée")
            return
        
        print(f"✅ Connecté en tant que admin (UID: {uid})\n")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Ajouter les champs véhicule à maintenance.equipment
        print("📋 Ajout champs véhicule à maintenance.equipment:")
        for field in VEHICLE_FIELDS:
            create_custom_field(models, uid, ODOO_ADMIN_API_KEY, field)
        
        print("\n📋 Ajout champs supplémentaires à maintenance.request:")
        for field in MAINTENANCE_FIELDS:
            create_custom_field(models, uid, ODOO_ADMIN_API_KEY, field)
        
        print("\n✅ Terminé !")
        print("\n💡 Les champs sont maintenant disponibles dans:")
        print("   - maintenance.equipment (véhicules)")
        print("   - maintenance.request (interventions)")
        
        # Vérifier les champs disponibles
        print("\n🔍 Vérification des champs equipment disponibles:")
        equipment_fields = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'maintenance.equipment', 'fields_get',
            [],
            {'attributes': ['string', 'type']}
        )
        
        custom_fields = [f for f in equipment_fields.keys() if f.startswith('x_')]
        print(f"   Champs custom trouvés: {len(custom_fields)}")
        for field in sorted(custom_fields):
            print(f"   - {field}: {equipment_fields[field]['string']}")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
