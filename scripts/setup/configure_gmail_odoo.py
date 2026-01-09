#!/usr/bin/env python3
"""
Configurer le serveur Gmail IMAP/SMTP dans Odoo
Utilise les credentials du fichier .env
"""
import os
import xmlrpc.client
from dotenv import load_dotenv

load_dotenv()

ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "odoo")
ODOO_ADMIN_API_KEY = os.getenv("ODOO_ADMIN_API_KEY")

# Credentials Gmail du .env (NEVER hardcode passwords!)
GMAIL_USER = os.getenv("GMAIL_USER")
GMAIL_PASSWORD = os.getenv("GMAIL_PASSWORD")
GMAIL_IMAP_SERVER = os.getenv("GMAIL_IMAP_SERVER", "imap.gmail.com")

if not GMAIL_USER or not GMAIL_PASSWORD:
    print("❌ GMAIL_USER and GMAIL_PASSWORD must be set in .env file!")
    exit(1)

def main():
    try:
        print("📧 Configuration Gmail pour Odoo\n")
        
        # Connexion
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
        
        if not uid:
            print("❌ Authentification échouée")
            return
        
        print(f"✅ Connecté en tant que admin (UID: {uid})\n")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # 1. Configurer serveur IMAP (réception emails)
        print("📥 Configuration serveur IMAP Gmail...")
        
        # Vérifier si le serveur existe déjà
        imap_servers = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'fetchmail.server', 'search_read',
            [[['server', '=', GMAIL_IMAP_SERVER], ['user', '=', GMAIL_USER]]],
            {'fields': ['id', 'name', 'server', 'user']}
        )
        
        imap_data = {
            'name': f'Gmail - {GMAIL_USER}',
            'server': GMAIL_IMAP_SERVER,
            'port': 993,
            'server_type': 'imap',
            'is_ssl': True,
            'user': GMAIL_USER,
            'password': GMAIL_PASSWORD,
            'state': 'draft',  # Commence en draft pour tester
            'priority': 5,
        }
        
        if imap_servers:
            imap_id = imap_servers[0]['id']
            models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'fetchmail.server', 'write',
                [[imap_id], imap_data]
            )
            print(f"   ✅ Serveur IMAP mis à jour (ID: {imap_id})")
        else:
            imap_id = models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'fetchmail.server', 'create',
                [imap_data]
            )
            print(f"   ✅ Serveur IMAP créé (ID: {imap_id})")
        
        # 2. Configurer serveur SMTP (envoi emails)
        print("\n📤 Configuration serveur SMTP Gmail...")
        
        # Vérifier si le serveur existe déjà
        smtp_servers = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.mail_server', 'search_read',
            [[['smtp_host', '=', 'smtp.gmail.com'], ['smtp_user', '=', GMAIL_USER]]],
            {'fields': ['id', 'name', 'smtp_host', 'smtp_user']}
        )
        
        smtp_data = {
            'name': f'Gmail SMTP - {GMAIL_USER}',
            'smtp_host': 'smtp.gmail.com',
            'smtp_port': 587,
            'smtp_encryption': 'starttls',
            'smtp_authentication': 'login',
            'smtp_user': GMAIL_USER,
            'smtp_pass': GMAIL_PASSWORD,
            'sequence': 10,
            'active': True,
        }
        
        if smtp_servers:
            smtp_id = smtp_servers[0]['id']
            models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'ir.mail_server', 'write',
                [[smtp_id], smtp_data]
            )
            print(f"   ✅ Serveur SMTP mis à jour (ID: {smtp_id})")
        else:
            smtp_id = models.execute_kw(
                ODOO_DB, uid, ODOO_ADMIN_API_KEY,
                'ir.mail_server', 'create',
                [smtp_data]
            )
            print(f"   ✅ Serveur SMTP créé (ID: {smtp_id})")
        
        # 3. Vérifier la configuration
        print("\n🔍 Vérification de la configuration...")
        
        imap_config = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'fetchmail.server', 'read',
            [imap_id],
            {'fields': ['name', 'server', 'port', 'user', 'state']}
        )[0]
        
        print(f"\n📥 IMAP Configuration:")
        print(f"   Nom: {imap_config['name']}")
        print(f"   Serveur: {imap_config['server']}:{imap_config['port']}")
        print(f"   Utilisateur: {imap_config['user']}")
        print(f"   État: {imap_config['state']}")
        
        smtp_config = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'ir.mail_server', 'read',
            [smtp_id],
            {'fields': ['name', 'smtp_host', 'smtp_port', 'smtp_user', 'active']}
        )[0]
        
        print(f"\n📤 SMTP Configuration:")
        print(f"   Nom: {smtp_config['name']}")
        print(f"   Serveur: {smtp_config['smtp_host']}:{smtp_config['smtp_port']}")
        print(f"   Utilisateur: {smtp_config['smtp_user']}")
        print(f"   Actif: {smtp_config['active']}")
        
        print("\n✅ Configuration Gmail terminée !")
        
        print("\n⚠️  IMPORTANT - Mots de passe d'application Gmail:")
        print("   1. Va sur https://myaccount.google.com/apppasswords")
        print("   2. Crée un mot de passe d'application pour 'Odoo'")
        print("   3. Remplace le mot de passe dans Odoo avec ce mot de passe d'application")
        print("   4. Ou mets à jour GMAIL_PASSWORD dans le .env avec le mot de passe d'app")
        
        print("\n📍 Dans Odoo:")
        print("   - IMAP: Paramètres → Technique → Serveurs de messagerie entrants")
        print("   - SMTP: Paramètres → Technique → Serveurs de messagerie sortants")
        print("   - Tester la connexion avec le bouton 'Tester et confirmer'")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
