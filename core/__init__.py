"""
Core utilities for Odoo API
"""
from .auth import verify_api_key, load_api_keys, API_KEYS
from .odoo_utils import (
    get_odoo_connection,
    odoo_str,
    odoo_list,
    odoo_bool,
    odoo_float,
    fetch_user_details,
    ODOO_URL,
    ODOO_DB,
    ODOO_ADMIN_PASSWORD
)
from .module_checker import get_installed_modules, get_available_routers, is_module_installed

__all__ = [
    'verify_api_key',
    'load_api_keys',
    'API_KEYS',
    'get_odoo_connection',
    'odoo_str',
    'odoo_list',
    'odoo_bool',
    'odoo_float',
    'fetch_user_details',
    'get_installed_modules',
    'get_available_routers',
    'is_module_installed',
    'ODOO_URL',
    'ODOO_DB',
    'ODOO_ADMIN_PASSWORD'
]
