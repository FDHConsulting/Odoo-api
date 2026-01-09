"""
Odoo connection and data transformation utilities
Handles XML-RPC connections and Odoo's False/None conversions
"""
import os
import logging
import xmlrpc.client
from typing import Optional
from fastapi import HTTPException

logger = logging.getLogger(__name__)

# Odoo connection settings
ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "odoo")
ODOO_ADMIN_PASSWORD = os.getenv("ODOO_ADMIN_PASSWORD", "admin")


def get_odoo_connection(credentials: dict) -> tuple:
    """
    Establish connection to Odoo via XML-RPC.
    
    Args:
        credentials: User credentials dict with keys: user, password, email
        
    Returns:
        tuple: (models_proxy, uid, password) for XML-RPC calls
        
    Raises:
        HTTPException: 401 if authentication fails, 503 if connection error
    """
    try:
        common = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/common')
        models = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/object')
        
        # Authenticate
        uid = common.authenticate(ODOO_DB, credentials['user'], credentials['password'], {})
        
        if not uid:
            raise HTTPException(
                status_code=401,
                detail=f"Odoo authentication failed for {credentials['user']}"
            )
        
        logger.info(f"✅ Odoo auth OK: {credentials['user']} (UID: {uid})")
        return models, uid, credentials['password']
    
    except xmlrpc.client.Fault as e:
        logger.error(f"❌ Odoo RPC Error: {e}")
        raise HTTPException(status_code=503, detail=f"Odoo error: {e.faultString}")
    except Exception as e:
        logger.error(f"❌ Connection error: {e}")
        raise HTTPException(status_code=503, detail=f"Failed to connect to Odoo: {str(e)}")


# ============================================================================
# Odoo value sanitization (False → None)
# ============================================================================

def odoo_str(value) -> Optional[str]:
    """Convert Odoo value to string or None (handles False)"""
    if value is False or value is None:
        return None
    return str(value) if value else None


def odoo_list(value) -> Optional[list]:
    """Convert Odoo value to list or None (handles False)"""
    if value is False or value is None:
        return None
    return value if isinstance(value, list) else None


def odoo_bool(value) -> bool:
    """Convert Odoo value to bool (handles Odoo's False)"""
    return bool(value) if value is not False else False


def odoo_float(value) -> Optional[float]:
    """Convert Odoo value to float or None"""
    if value is False or value is None:
        return None
    return float(value) if value else None


def fetch_user_details(models, uid, password, user_ids: list) -> dict:
    """
    Fetch user details for given IDs from Odoo.
    
    Args:
        models: XML-RPC models proxy
        uid: Odoo user ID (authenticated)
        password: User password for XML-RPC
        user_ids: List of user IDs to fetch
        
    Returns:
        dict: Mapping of user_id -> user_record
    """
    if not user_ids:
        return {}
    try:
        users = models.execute_kw(
            ODOO_DB, uid, password,
            'res.users', 'read',
            [user_ids],
            {'fields': ['id', 'login', 'name']}
        )
        return {u['id']: u for u in users}
    except Exception as e:
        logger.warning(f"⚠️ Could not fetch user details: {e}")
        return {}
