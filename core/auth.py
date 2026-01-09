"""
Authentication utilities for Odoo API
Handles API key verification and loading from environment
"""
import os
import logging
from fastapi import HTTPException, Header
from typing import Optional

logger = logging.getLogger(__name__)

# Global API keys storage
API_KEYS = {}

# Odoo API keys for XML-RPC authentication
ODOO_ADMIN_API_KEY = os.getenv("ODOO_ADMIN_API_KEY", "")
ODOO_FRANCIS_API_KEY = os.getenv("ODOO_FRANCIS_API_KEY", "")


def load_api_keys():
    """
    Load API keys from environment variables.
    Called once at startup to populate the global API_KEYS dict.
    """
    global API_KEYS
    
    # Method 1: ODOO_APP_KEY (external API key) maps to admin with Odoo API key
    app_key = os.getenv("ODOO_APP_KEY")
    if app_key and ODOO_ADMIN_API_KEY:
        API_KEYS[app_key] = {
            "user": "admin",
            "password": ODOO_ADMIN_API_KEY,  # Use Odoo API key for XML-RPC auth
            "email": "admin"
        }
        logger.info(f"✅ Loaded ODOO_APP_KEY → admin (Odoo API key)")
    
    # Method 2: Francis external key maps to francis with Odoo API key
    francis_ext_key = os.getenv("ODOO_FRANCIS_API_KEY")  
    if francis_ext_key:
        API_KEYS[francis_ext_key] = {
            "user": "francis@dehertogh.org",
            "password": francis_ext_key,  # Francis's key is both external AND Odoo key
            "email": "francis@dehertogh.org"
        }
        logger.info(f"✅ Loaded ODOO_FRANCIS_API_KEY → francis")
    
    # Method 3: Admin external key  
    admin_ext_key = os.getenv("ODOO_ADMIN_API_KEY")
    if admin_ext_key:
        API_KEYS[admin_ext_key] = {
            "user": "admin",
            "password": admin_ext_key,  # Admin's Odoo API key
            "email": "admin"
        }
        logger.info(f"✅ Loaded ODOO_ADMIN_API_KEY → admin")
    
    logger.info(f"📋 Total API keys loaded: {len(API_KEYS)}")


def verify_api_key(authorization: Optional[str] = Header(None)) -> dict:
    """
    Verify API Key from Authorization header and return user credentials.
    
    Args:
        authorization: Authorization header value (format: "Bearer <api_key>")
        
    Returns:
        dict: User credentials with keys: user, password, email
        
    Raises:
        HTTPException: 401 if authorization is missing or invalid
    """
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")
    
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid format. Use: Bearer <api_key>")
    
    api_key = parts[1]
    
    if api_key not in API_KEYS:
        logger.warning(f"❌ Invalid API key attempted: {api_key[:8]}...")
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    logger.info(f"✅ Valid API key for: {API_KEYS[api_key]['email']}")
    return API_KEYS[api_key]
