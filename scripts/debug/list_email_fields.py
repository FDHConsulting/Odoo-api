#!/usr/bin/env python3
"""
Lister les champs disponibles pour fetchmail.server et ir.mail_server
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
        print("🔍 Liste des champs Odoo pour email\n")
        
        # Connexion
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
        
        if not uid:
            print("❌ Authentification échouée")
            return
        
        print(f"✅ Connecté (UID: {uid})\n")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Champs fetchmail.server (IMAP)
        print("📥 Champs fetchmail.server (IMAP):")
        imap_fields = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'fetchmail.server', 'fields_get',
            [],
            {'attributes': ['string', 'type', 'required']}
        )
        
        for field_name in sorted(imap_fields.keys()):
            field = imap_fields[field_name]
            required = " (requis)" if field.get('required') else ""
            print(f"   {field_name}: {field['string']}{required}")
        
        # Champs ir.mail_server (SMTP)
        print("\n📤 Champs ir.mail_server (SMTP):")
        smtp_fields = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.mail_server', 'fields_get',
            [],
            {'attributes': ['string', 'type', 'required']}
        )
        
        for field_name in sorted(smtp_fields.keys()):
            field = smtp_fields[field_name]
            required = " (requis)" if field.get('required') else ""
            print(f"   {field_name}: {field['string']}{required}")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")

if __name__ == "__main__":
    main()
