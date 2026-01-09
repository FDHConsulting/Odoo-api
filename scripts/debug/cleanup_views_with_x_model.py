#!/usr/bin/env python3
"""
Lister toutes les vues qui référencent x_model et les supprimer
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
        print("🔍 Recherche des vues contenant x_model\n")
        
        # Connexion
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
        
        if not uid:
            print("❌ Authentification échouée")
            return
        
        print(f"✅ Connecté en tant que admin (UID: {uid})\n")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Chercher toutes les vues de maintenance.equipment
        views = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.ui.view', 'search_read',
            [[['model', '=', 'maintenance.equipment']]],
            {'fields': ['id', 'name', 'arch_db', 'inherit_id']}
        )
        
        print(f"📋 {len(views)} vues trouvées pour maintenance.equipment\n")
        
        views_with_x_model = []
        for view in views:
            if 'x_model' in view['arch_db']:
                views_with_x_model.append(view)
                parent = view['inherit_id'][1] if view['inherit_id'] else 'Vue principale'
                print(f"   🔍 Vue ID={view['id']}: {view['name']}")
                print(f"      Hérite de: {parent}")
                print()
        
        if not views_with_x_model:
            print("✅ Aucune vue ne contient x_model")
            return
        
        print(f"\n⚠️  {len(views_with_x_model)} vue(s) contien(nen)t x_model")
        print("\n🗑️  Suppression des vues héritées...")
        
        for view in views_with_x_model:
            # Ne supprimer que les vues héritées (pas les vues principales)
            if view['inherit_id']:
                try:
                    models.execute_kw(
                        ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                        'ir.ui.view', 'unlink',
                        [[view['id']]]
                    )
                    print(f"   ✅ Vue supprimée: {view['name']} (ID: {view['id']})")
                except Exception as e:
                    print(f"   ❌ Erreur suppression {view['name']}: {e}")
            else:
                print(f"   ⏭️  Vue principale conservée: {view['name']}")
        
        print("\n✅ Nettoyage terminé ! Tu peux maintenant transformer x_model")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
