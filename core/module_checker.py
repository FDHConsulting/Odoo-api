"""
Odoo module detection and caching
Detects installed modules at startup for conditional router loading
"""
import os
import logging
import xmlrpc.client
from typing import List, Dict

logger = logging.getLogger(__name__)

# Module cache (persists for lifetime of app)
_MODULE_CACHE: List[str] = None

# Odoo settings
ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "odoo")
ODOO_ADMIN_PASSWORD = os.getenv("ODOO_ADMIN_PASSWORD", "admin")

# Module name to router mapping
MODULE_ROUTER_MAP = {
    'garage_simple': 'garage',
    'btp_chantier': 'btp',  # ⚠️ Singular in module name!
    'project': 'tasks',
    'crm': 'crm',
    'base': 'contacts',  # ⚠️ base is always installed
    'sale': 'sale',
    'sale_management': 'openai_tools'
}


def _detect_from_odoo() -> List[str]:
    """
    Query Odoo to get list of installed modules.
    This is an expensive operation (XML-RPC call).
    
    Returns:
        List of installed module technical names
    """
    try:
        common = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/common')
        models = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/object')
        
        # Authenticate as admin
        uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_PASSWORD, {})
        
        if not uid:
            logger.error("❌ Cannot authenticate to Odoo for module detection")
            return []
        
        # Search for installed modules
        module_ids = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_PASSWORD,
            'ir.module.module', 'search',
            [[('state', '=', 'installed')]]
        )
        
        if not module_ids:
            logger.warning("⚠️ No installed modules found in Odoo")
            return []
        
        # Read module names
        modules = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_PASSWORD,
            'ir.module.module', 'read',
            [module_ids],
            {'fields': ['name', 'state']}
        )
        
        installed = [m['name'] for m in modules if m['state'] == 'installed']
        logger.info(f"🔍 Detected {len(installed)} installed Odoo modules")
        
        return installed
        
    except Exception as e:
        logger.error(f"❌ Failed to detect Odoo modules: {e}")
        return []


def get_installed_modules(force_refresh: bool = False) -> List[str]:
    """
    Get list of installed Odoo modules (cached).
    
    This function caches the result for the lifetime of the application.
    To refresh the cache, restart the application or call with force_refresh=True.
    
    Args:
        force_refresh: Force re-detection of modules (default: False)
        
    Returns:
        List of installed module technical names
    """
    global _MODULE_CACHE
    
    if _MODULE_CACHE is None or force_refresh:
        logger.info("🔍 Detecting installed Odoo modules...")
        _MODULE_CACHE = _detect_from_odoo()
        
        # Log detected modules
        if _MODULE_CACHE:
            logger.info(f"✅ Installed modules: {', '.join(_MODULE_CACHE)}")
        else:
            logger.warning("⚠️ No modules detected or detection failed")
    
    return _MODULE_CACHE


def get_available_routers() -> Dict[str, str]:
    """
    Get mapping of available routers based on installed modules.
    
    Returns:
        Dict mapping router name to module name (e.g., {'garage': 'garage_simple'})
    """
    installed = get_installed_modules()
    available = {}
    
    for module_name, router_name in MODULE_ROUTER_MAP.items():
        if module_name in installed:
            available[router_name] = module_name
    
    return available


def is_module_installed(module_name: str) -> bool:
    """
    Check if a specific Odoo module is installed.
    
    Args:
        module_name: Technical name of the module (e.g., 'garage_simple')
        
    Returns:
        True if module is installed
    """
    return module_name in get_installed_modules()
