#!/usr/bin/env python3
"""
Check maintenance.request field details
"""
import os
import xmlrpc.client
from dotenv import load_dotenv

load_dotenv()

ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "odoo")
ODOO_ADMIN_API_KEY = os.getenv("ODOO_ADMIN_API_KEY")

try:
    # Connexion
    common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
    uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_API_KEY, {})
    
    print(f"✅ Connected as UID: {uid}")
    
    models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
    
    # Get field details for maintenance_type
    fields_info = models.execute_kw(
        ODOO_DB, uid, ODOO_ADMIN_API_KEY,
        'maintenance.request', 'fields_get',
        ['maintenance_type'],
        {'attributes': ['string', 'help', 'type', 'selection']}
    )
    
    print("\n📋 maintenance_type field details:")
    print(f"Type: {fields_info['maintenance_type']['type']}")
    print(f"String: {fields_info['maintenance_type']['string']}")
    
    if 'selection' in fields_info['maintenance_type']:
        print("\nValid values:")
        for key, label in fields_info['maintenance_type']['selection']:
            print(f"  - '{key}': {label}")
    
    # Check stage_id
    print("\n\n📋 stage_id field details:")
    stage_info = models.execute_kw(
        ODOO_DB, uid, ODOO_ADMIN_API_KEY,
        'maintenance.request', 'fields_get',
        ['stage_id'],
        {'attributes': ['string', 'help', 'type', 'relation']}
    )
    print(f"Type: {stage_info['stage_id']['type']}")
    print(f"Relation: {stage_info['stage_id'].get('relation')}")
    
    # List available stages
    stage_ids = models.execute_kw(
        ODOO_DB, uid, ODOO_ADMIN_API_KEY,
        'maintenance.stage', 'search',
        [[]]
    )
    
    if stage_ids:
        stages = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_API_KEY,
            'maintenance.stage', 'read',
            [stage_ids],
            {'fields': ['id', 'name', 'sequence']}
        )
        print("\nAvailable stages:")
        for stage in sorted(stages, key=lambda x: x['sequence']):
            print(f"  - ID {stage['id']}: {stage['name']} (seq: {stage['sequence']})")
    
except Exception as e:
    print(f"❌ Error: {e}")
