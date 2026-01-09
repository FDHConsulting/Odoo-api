"""
🌿 Odoo API - FastAPI Microservice Facade
Modular architecture with dynamic router loading based on installed Odoo modules

Features:
- Dynamic OpenAPI spec (routes only for installed modules)
- Modular routers (garage, btp, crm, tasks, contacts, openai_tools)
- Centralized auth & utilities (core/)
- Pydantic models (models/)

Authentication: Bearer token API keys
"""
import os
import logging
import xmlrpc.client
from datetime import datetime

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Security scheme
security = HTTPBearer()

# Import core utilities
from core import (
    load_api_keys,
    get_installed_modules,
    get_available_routers,
    ODOO_URL,
    ODOO_DB,
    ODOO_ADMIN_PASSWORD
)

# ============================================================================
# Configuration & Logging
# ============================================================================

log_level = os.getenv("LOG_LEVEL", "INFO")
logging.basicConfig(
    level=getattr(logging, log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================================
# FastAPI App
# ============================================================================

app = FastAPI(
    title="Odoo API - Modular Facade",
    description="""
🌿 FastAPI microservice for Odoo 18.0 with modular architecture.

## Architecture Features
- **Dynamic Router Loading**: Routes are included only if the corresponding Odoo module is installed
- **Modular Structure**: Separate routers for each business domain (Garage, BTP, CRM, Tasks, Contacts, OpenAI Tools)
- **Centralized Utilities**: Auth, Odoo connection, and helpers in `core/`
- **Type Safety**: Pydantic models in `models/`

## Available Modules (if installed)
- **Garage** (`garage_simple`): Vehicle and intervention management
- **BTP** (`btp_chantiers`): Construction site management
- **CRM** (`crm`): Leads and opportunities
- **Tasks** (`project`): Task and project management
- **Contacts** (`base`): Partners and users (always available)
- **OpenAI Tools** (`sale_management`): AI-powered quotation tools

## Authentication
All endpoints require Bearer token:
```
Authorization: Bearer YOUR_API_KEY
```

## OpenAPI Specification
The OpenAPI spec is **dynamic** - endpoints appear only if their required Odoo module is installed.
This prevents 404 errors for unavailable features and provides accurate API documentation.

## Health Check
Use `/health` to see which modules are installed and which routers are loaded.
""",
    version="3.0.0-modular",
    contact={"name": "Francis De Hertogh", "email": "francis@dehertogh.org"},
    servers=[
        {"url": "http://localhost:8006", "description": "Development server"},
        {"url": "http://localhost:8005", "description": "Alternative port"}
    ],
    openapi_tags=[
        {"name": "Health", "description": "Health check and system information"},
        {"name": "Test", "description": "Test endpoints (no auth)"},
        {"name": "Garage", "description": "🚗 Vehicle and intervention management (garage_simple)"},
        {"name": "BTP", "description": "🏗️ Construction sites management (btp_chantiers)"},
        {"name": "Leads", "description": "🎯 CRM Leads and opportunities (crm)"},
        {"name": "Tasks", "description": "📋 Task and project management (project)"},
        {"name": "Contacts", "description": "👤 Partners and contacts (base)"},
        {"name": "Users", "description": "👥 User management (base)"},
        {"name": "OpenAI Tools", "description": "🤖 AI-powered quotation tools (sale_management)"}
    ],
    root_path="",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add security scheme to OpenAPI
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    
    from fastapi.openapi.utils import get_openapi
    
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    
    # Add security schemes
    if "components" not in openapi_schema:
        openapi_schema["components"] = {}
    
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "API Key",
            "description": "Enter your API key as Bearer token"
        }
    }
    
    # Apply security to all operations except Test endpoints
    for path in openapi_schema["paths"].values():
        for operation in path.values():
            if isinstance(operation, dict) and "operationId" in operation:
                # Skip test and health endpoints
                if operation.get("tags") and not any(tag in ["Test", "Health"] for tag in operation.get("tags", [])):
                    operation["security"] = [{"BearerAuth": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Startup Event - Dynamic Router Loading
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """
    Load API keys and dynamically include routers based on installed Odoo modules
    """
    logger.info("🚀 Starting Odoo API Facade...")
    
    # Load API keys from environment
    load_api_keys()
    
    # Detect installed Odoo modules
    try:
        installed_modules = get_installed_modules()
        logger.info(f"📦 Detected {len(installed_modules)} installed Odoo modules")
        logger.info(f"   Modules: {', '.join(sorted(installed_modules))}")
    except Exception as e:
        logger.error(f"❌ Failed to detect Odoo modules: {e}")
        logger.warning("⚠️ Continuing without module detection - all routers will be loaded")
        installed_modules = []
    
    # Get available routers mapping
    available_routers = get_available_routers()
    logger.info(f"📋 Available routers: {', '.join(sorted(available_routers.values()))}")
    
    # Dynamically import and include routers for installed modules
    loaded_count = 0
    for router_name, module_name in available_routers.items():
        # router_name = fichier router (garage, btp, tasks, etc.)
        # module_name = module Odoo (garage_simple, btp_chantier, project, etc.)
        try:
            # Dynamic import: from routers.{router_name} import router
            router_module = __import__(f"routers.{router_name}", fromlist=["router"])
            app.include_router(router_module.router)
            logger.info(f"✅ Router '{router_name}' loaded (Odoo module: {module_name})")
            loaded_count += 1
        except Exception as e:
            logger.error(f"❌ Failed to load router '{router_name}': {e}")
            import traceback
            logger.error(traceback.format_exc())
    
    logger.info(f"🎉 Startup complete! {loaded_count}/{len(available_routers)} routers loaded")
    logger.info(f"📚 OpenAPI docs available at: {ODOO_URL.replace(':8069', ':8006')}/docs")


# ============================================================================
# Health Check Endpoint
# ============================================================================

@app.get("/health", tags=["Health"])
async def health_check():
    """
    🏥 Health check endpoint
    
    Returns service status and installed Odoo modules information.
    Useful for monitoring and debugging router loading issues.
    """
    try:
        installed_modules = get_installed_modules()
        available_routers = get_available_routers()
        
        # Determine which routers are loaded
        loaded_routers = []
        skipped_routers = []
        
        for module_name, router_name in available_routers.items():
            if module_name in installed_modules or router_name == "contacts":
                loaded_routers.append({"router": router_name, "module": module_name})
            else:
                skipped_routers.append({"router": router_name, "module": module_name})
        
        return {
            "status": "healthy",
            "service": "Odoo API Facade",
            "version": "3.0.0-modular",
            "timestamp": datetime.now().isoformat(),
            "odoo": {
                "url": ODOO_URL,
                "database": ODOO_DB
            },
            "modules": {
                "installed": sorted(installed_modules),
                "count": len(installed_modules)
            },
            "routers": {
                "loaded": loaded_routers,
                "skipped": skipped_routers,
                "loaded_count": len(loaded_routers),
                "total_available": len(available_routers)
            },
            "architecture": {
                "type": "modular",
                "features": [
                    "Dynamic router loading",
                    "Conditional OpenAPI spec",
                    "Module detection caching",
                    "Centralized auth & utils"
                ]
            },
            "endpoints": {
                "docs": f"{ODOO_URL.replace(':8069', ':8006')}/docs",
                "redoc": f"{ODOO_URL.replace(':8069', ':8006')}/redoc",
                "openapi": f"{ODOO_URL.replace(':8069', ':8006')}/openapi.json"
            }
        }
    except Exception as e:
        logger.error(f"❌ Health check error: {e}")
        return {
            "status": "degraded",
            "service": "Odoo API Facade",
            "timestamp": datetime.now().isoformat(),
            "error": str(e),
            "note": "Module detection failed, but service may still work"
        }


# ============================================================================
# Test Endpoint (No Auth)
# ============================================================================

@app.get("/test/todos", tags=["Test"])
async def test_get_todos(limit: int = Query(5, ge=1, le=20)):
    """
    🧪 Test endpoint (no authentication required)
    
    Queries a few tasks from Odoo without authentication.
    Useful for quick connectivity tests and debugging.
    
    **Note**: This endpoint bypasses authentication and uses admin credentials.
    Use only for testing/debugging purposes.
    """
    try:
        common = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/common')
        models = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/object')
        
        uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_PASSWORD, {})
        if not uid:
            raise HTTPException(status_code=500, detail="Odoo authentication failed (admin)")
        
        tasks = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_PASSWORD,
            'project.task', 'search_read', [[]],
            {'fields': ['id', 'name', 'state', 'user_ids'], 'limit': limit}
        )
        
        return {
            "success": True,
            "tasks": tasks,
            "count": len(tasks),
            "limit": limit,
            "odoo_url": ODOO_URL,
            "odoo_db": ODOO_DB,
            "note": "Test endpoint - authentication bypassed (admin user)"
        }
    except Exception as e:
        logger.error(f"❌ Test endpoint error: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": str(e),
                "odoo_url": ODOO_URL,
                "odoo_db": ODOO_DB,
                "suggestion": "Check Odoo connectivity and admin password"
            }
        )


@app.get("/test/sale_orders", tags=["Test"])
def test_sale_orders_for_didier():
    """Test endpoint: Get sale orders for Didier Luyten (no auth required)"""
    try:
        common = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/common')
        models = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/object')
        
        uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_PASSWORD, {})
        if not uid:
            raise HTTPException(status_code=500, detail="Odoo authentication failed (admin)")
        
        # Search for Didier Luyten
        partner_ids = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_PASSWORD,
            'res.partner', 'search',
            [[('name', 'ilike', 'Didier Luyten')]]
        )
        
        if not partner_ids:
            return {
                "success": False,
                "message": "Didier Luyten not found",
                "partner_ids": []
            }
        
        # Search sale orders
        order_ids = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_PASSWORD,
            'sale.order', 'search',
            [[('partner_id', 'in', partner_ids)]],
            {'order': 'date_order desc'}
        )
        
        if not order_ids:
            return {
                "success": True,
                "partner_ids": partner_ids,
                "message": "No sale orders found for Didier Luyten",
                "orders": []
            }
        
        # Read sale order details
        orders = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_PASSWORD,
            'sale.order', 'read',
            [order_ids],
            {'fields': [
                'name', 'partner_id', 'date_order', 'validity_date',
                'amount_untaxed', 'amount_tax', 'amount_total',
                'state', 'user_id', 'order_line'
            ]}
        )
        
        return {
            "success": True,
            "partner_ids": partner_ids,
            "orders": orders,
            "count": len(orders),
            "note": "Test endpoint - authentication bypassed (admin user)"
        }
    except Exception as e:
        logger.error(f"❌ Test sale orders error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Application Info
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    logger.info("🚀 Starting Odoo API Facade in development mode...")
    logger.info(f"📍 Odoo URL: {ODOO_URL}")
    logger.info(f"📊 Database: {ODOO_DB}")
    uvicorn.run(app, host="0.0.0.0", port=8006, log_level="info")
