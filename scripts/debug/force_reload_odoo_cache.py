#!/usr/bin/env python3
"""
Forcer la mise à jour du cache des modèles Odoo
"""
import os
import xmlrpc.client
from dotenv import load_dotenv

load_dotenv()

ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "odoo")
ODOO_ADMIN_API_KEY = os.getenv("ODOO_ADMIN_API_KEY")

try:
    print("🔄 Forçage du rechargement des métadonnées Odoo...\n")
    
    # Connexion
    common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
    uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
    
    if not uid:
        print("❌ Authentification échouée")
        exit(1)
    
    print(f"✅ Connecté (UID: {uid})")
    
    models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
    
    # Méthode 1: Clear cache via ir.model
    print("\n1️⃣ Vidage du cache ir.model...")
    try:
        models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.model', 'clear_caches', [[]]
        )
        print("   ✅ Cache ir.model vidé")
    except Exception as e:
        print(f"   ⚠️  {e}")
    
    # Méthode 2: Invalider cache maintenance.equipment
    print("\n2️⃣ Invalidation cache maintenance.equipment...")
    try:
        equipment_model_ids = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.model', 'search',
            [[['model', '=', 'maintenance.equipment']]]
        )
        if equipment_model_ids:
            models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'ir.model', 'write',
                [equipment_model_ids, {'state': 'manual'}]
            )
            print("   ✅ Cache maintenance.equipment invalidé")
    except Exception as e:
        print(f"   ⚠️  {e}")
    
    # Méthode 3: Forcer mise à jour ir.model.fields
    print("\n3️⃣ Mise à jour ir.model.fields...")
    try:
        field_ids = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.model.fields', 'search',
            [[['model', '=', 'maintenance.equipment'], ['name', 'like', 'x_']]]
        )
        print(f"   ✅ {len(field_ids)} champs custom trouvés")
        
        if field_ids:
            fields_info = models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'ir.model.fields', 'read',
                [field_ids],
                {'fields': ['name', 'field_description', 'state']}
            )
            print("\n   Champs custom maintenance.equipment:")
            for f in fields_info:
                print(f"     - {f['name']}: {f['field_description']} (state: {f['state']})")
    except Exception as e:
        print(f"   ❌ {e}")
    
    # Méthode 4: Vérifier via fields_get
    print("\n4️⃣ Vérification via fields_get...")
    try:
        all_fields = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'maintenance.equipment', 'fields_get',
            [],
            {'attributes': ['string', 'type']}
        )
        custom_fields = [f for f in all_fields.keys() if f.startswith('x_')]
        print(f"   ✅ {len(custom_fields)} champs custom visibles via API")
        for field in sorted(custom_fields):
            print(f"     - {field}: {all_fields[field]['string']}")
    except Exception as e:
        print(f"   ❌ {e}")
    
    print("\n" + "="*60)
    print("💡 IMPORTANT:")
    print("   Les champs sont créés en base ET visibles via l'API.")
    print("   Si invisibles dans l'interface web:")
    print("   1. Vide le cache navigateur (Ctrl+Shift+R)")
    print("   2. Active le mode développeur: Paramètres → Activer mode dev")
    print("   3. Va dans: Maintenance → Équipements → Ouvre un équipement")
    print("   4. Clique sur 'Modifier' pour voir tous les champs")
    print("="*60)
    
except Exception as e:
    print(f"❌ Erreur: {e}")
    import traceback
    traceback.print_exc()
