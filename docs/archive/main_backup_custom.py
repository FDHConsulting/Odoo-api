"""
🌿 Odoo API - FastAPI Microservice (Users, Tasks, Projects, CRM)
Integrates with Odoo 18.0 To-Do Module via XML-RPC
Authentication: Simple API Key from environment variables

No external dependencies (UserManager, DatabaseManager) - Docker friendly!
"""

import os
import logging
import xmlrpc.client
from typing import List, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ============================================================================
# Configuration & Logging
# ============================================================================

log_level = os.getenv("LOG_LEVEL", "INFO")
logging.basicConfig(
    level=getattr(logging, log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Odoo connection settings
ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "odoo")
ODOO_ADMIN_PASSWORD = os.getenv("ODOO_ADMIN_PASSWORD", "admin")

# API Keys for authentication (simple env-based auth)
# Format: comma-separated key:user:password triplets
# ODOO_API_KEYS="key1:admin:password1,key2:francis@dehertogh.org:apikey2"
API_KEYS = {}

# Odoo API keys for XML-RPC authentication (different from external API keys!)
ODOO_ADMIN_API_KEY = os.getenv("ODOO_ADMIN_API_KEY", "")
ODOO_FRANCIS_API_KEY = os.getenv("ODOO_FRANCIS_API_KEY", "")

# Parse API keys from environment
def load_api_keys():
    """Load API keys from environment variables"""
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

load_api_keys()

# ============================================================================
# Pydantic Models
# ============================================================================

class TaskCreate(BaseModel):
    """Create a new To-Do task"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2048)
    priority: Optional[str] = Field("0", description="0=Normal, 1=Important, 2=Very Important")
    assigned_to: Optional[int] = Field(None, description="User ID to assign task to")

class TaskUpdate(BaseModel):
    """Update an existing To-Do task"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    priority: Optional[str] = None
    assigned_to: Optional[int] = None
    state: Optional[str] = Field(None, description="01_in_progress, 1_done, etc.")

class TaskResponse(BaseModel):
    """To-Do task response"""
    id: int
    name: str
    description: Optional[str] = None
    priority: str = "0"
    state: Optional[str] = None
    assigned_to: Optional[int] = None
    assigned_users: Optional[list] = None
    created_date: Optional[str] = None
    project_id: Optional[list] = None  # Can be False in Odoo, handled in endpoint
    is_closed: Optional[bool] = None
    is_todo: Optional[bool] = None
    
    class Config:
        # Allow False to be converted to None for project_id
        from_attributes = True

# ============================================================================
# FastAPI App
# ============================================================================

app = FastAPI(
    title="Odoo API",
    description="""
🌿 FastAPI microservice for Odoo 18.0 To-Do module integration.

## Authentication
All endpoints require Bearer token:
```
Authorization: Bearer YOUR_API_KEY
```

## User IDs
- admin (ID: 2) - Mitchell Admin
- francis@dehertogh.org (ID: 8) - Francis De Hertogh
""",
    version="2.1.0",
    contact={"name": "Francis De Hertogh", "email": "francis@dehertogh.org"},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# Authentication & Connection
# ============================================================================

def verify_api_key(authorization: str = None) -> dict:
    """Verify API Key and return user credentials"""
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


def get_odoo_connection(credentials: dict) -> tuple:
    """
    Establish connection to Odoo via XML-RPC.
    Returns: (models_proxy, uid, password)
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
# Helper: Odoo value sanitization (False → None)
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
    """Convert Odoo value to bool"""
    return bool(value) if value is not False else False

def odoo_float(value) -> Optional[float]:
    """Convert Odoo value to float or None"""
    if value is False or value is None:
        return None
    return float(value) if value else None

# ============================================================================
# Helper: Fetch user details
# ============================================================================

def fetch_user_details(models, uid, password, user_ids: list) -> dict:
    """Fetch user details for given IDs"""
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

# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/health", tags=["Health"])
async def health_check():
    """Health check"""
    return {
        "status": "healthy",
        "service": "Odoo API",
        "timestamp": datetime.now().isoformat(),
        "odoo_url": ODOO_URL
    }


@app.get("/todos/", response_model=List[TaskResponse], tags=["Tasks"])
async def list_todos(
    limit: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    authorization: str = Header(None)
):
    """📋 List all To-Do tasks"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        task_ids = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'search', [[]],
            {'limit': limit, 'offset': offset}
        )
        
        if not task_ids:
            return []
        
        tasks = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'read', [task_ids],
            {'fields': ['name', 'description', 'priority', 'create_date', 'state', 'user_ids', 'project_id', 'is_closed']}
        )
        
        # Fetch user details
        all_user_ids = set()
        for t in tasks:
            all_user_ids.update(t.get('user_ids', []))
        user_map = fetch_user_details(models, uid, password, list(all_user_ids))
        
        return [
            TaskResponse(
                id=t['id'],
                name=t.get('name', ''),
                description=str(t.get('description', '') or ''),
                priority=t.get('priority', '0'),
                state=t.get('state', ''),
                assigned_to=t.get('user_ids', [None])[0] if t.get('user_ids') else None,
                assigned_users=[user_map.get(uid) for uid in t.get('user_ids', []) if uid in user_map],
                created_date=t.get('create_date', ''),
                project_id=t.get('project_id') if isinstance(t.get('project_id'), list) else None,
                is_closed=t.get('is_closed'),
                is_todo=t.get('project_id') is False,
            )
            for t in tasks
        ]
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=500, detail=f"Odoo error: {e.faultString}")


@app.get("/todos/search", tags=["Tasks"])
async def search_todos(
    name: Optional[str] = Query(None, description="Search by name (LIKE)"),
    user_login: Optional[str] = Query(None, description="Filter by user login"),
    user_name: Optional[str] = Query(None, description="Filter by user name"),
    state: Optional[str] = Query(None, description="Filter by state"),
    limit: int = Query(50, ge=1, le=1000),
    authorization: str = Header(None)
):
    """🔍 Search tasks with filters"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        # Build domain
        domain = []
        
        if name:
            domain.append(('name', 'ilike', name))
        if state:
            domain.append(('state', '=', state))
        
        # User filter (requires sub-query)
        if user_login or user_name:
            user_domain = []
            if user_login:
                user_domain.append(('login', 'ilike', user_login))
            if user_name:
                user_domain.append(('name', 'ilike', user_name))
            
            user_ids = models.execute_kw(
                ODOO_DB, uid, password,
                'res.users', 'search', [user_domain]
            )
            if user_ids:
                domain.append(('user_ids', 'in', user_ids))
            else:
                return []  # No matching users
        
        task_ids = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'search', [domain],
            {'limit': limit, 'order': 'create_date desc'}
        )
        
        if not task_ids:
            return []
        
        tasks = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'read', [task_ids],
            {'fields': ['name', 'description', 'priority', 'create_date', 'state', 'user_ids', 'project_id', 'is_closed']}
        )
        
        # Fetch user details
        all_user_ids = set()
        for t in tasks:
            all_user_ids.update(t.get('user_ids', []))
        user_map = fetch_user_details(models, uid, password, list(all_user_ids))
        
        return [
            {
                "id": t['id'],
                "name": t.get('name', ''),
                "description": str(t.get('description', '') or ''),
                "priority": t.get('priority', '0'),
                "state": t.get('state', ''),
                "assigned_to": t.get('user_ids', [None])[0] if t.get('user_ids') else None,
                "assigned_users": [user_map.get(uid) for uid in t.get('user_ids', []) if uid in user_map],
                "created_date": t.get('create_date', ''),
                "project_id": t.get('project_id'),
                "is_closed": t.get('is_closed'),
                "is_todo": t.get('project_id') is False,
            }
            for t in tasks
        ]
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=500, detail=f"Odoo error: {e.faultString}")


@app.get("/todos/{task_id}", response_model=TaskResponse, tags=["Tasks"])
async def get_todo(task_id: int, authorization: str = Header(None)):
    """📄 Get a specific task"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        tasks = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'read', [[task_id]],
            {'fields': ['name', 'description', 'priority', 'create_date', 'state', 'user_ids', 'project_id', 'is_closed']}
        )
        
        if not tasks:
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
        
        t = tasks[0]
        user_map = fetch_user_details(models, uid, password, t.get('user_ids', []))
        
        return TaskResponse(
            id=t['id'],
            name=t.get('name', ''),
            description=str(t.get('description', '') or ''),
            priority=t.get('priority', '0'),
            state=t.get('state', ''),
            assigned_to=t.get('user_ids', [None])[0] if t.get('user_ids') else None,
            assigned_users=[user_map.get(uid) for uid in t.get('user_ids', []) if uid in user_map],
            created_date=t.get('create_date', ''),
            project_id=t.get('project_id') if isinstance(t.get('project_id'), list) else None,
            is_closed=t.get('is_closed'),
            is_todo=t.get('project_id') is False,
        )
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=500, detail=f"Odoo error: {e.faultString}")


@app.post("/todos/", response_model=TaskResponse, tags=["Tasks"])
async def create_todo(task: TaskCreate, authorization: str = Header(None)):
    """✅ Create a new task"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        vals = {
            'name': task.name,
            'description': task.description or "",
            'priority': task.priority or "0",
        }
        
        if task.assigned_to:
            vals['user_ids'] = [(6, 0, [task.assigned_to])]
        
        task_id = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'create', [vals]
        )
        
        logger.info(f"✅ Task created: ID {task_id}")
        
        # Read back
        tasks = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'read', [[task_id]],
            {'fields': ['name', 'description', 'priority', 'create_date', 'state', 'user_ids']}
        )
        
        t = tasks[0]
        return TaskResponse(
            id=t['id'],
            name=t.get('name', ''),
            description=str(t.get('description', '') or ''),
            priority=t.get('priority', '0'),
            state=t.get('state', ''),
            assigned_to=t.get('user_ids', [None])[0] if t.get('user_ids') else None,
            created_date=t.get('create_date', ''),
        )
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=400, detail=f"Odoo error: {e.faultString}")


@app.put("/todos/{task_id}", response_model=TaskResponse, tags=["Tasks"])
async def update_todo(task_id: int, task: TaskUpdate, authorization: str = Header(None)):
    """✏️ Update a task"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        vals = {}
        if task.name is not None:
            vals['name'] = task.name
        if task.description is not None:
            vals['description'] = task.description
        if task.priority is not None:
            vals['priority'] = task.priority
        if task.state is not None:
            vals['state'] = task.state
        if task.assigned_to is not None:
            vals['user_ids'] = [(6, 0, [task.assigned_to])]
        
        if not vals:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        result = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'write', [[task_id], vals]
        )
        
        if not result:
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
        
        logger.info(f"✅ Task {task_id} updated")
        
        # Read back
        tasks = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'read', [[task_id]],
            {'fields': ['name', 'description', 'priority', 'create_date', 'state', 'user_ids', 'project_id', 'is_closed']}
        )
        
        t = tasks[0]
        return TaskResponse(
            id=t['id'],
            name=t.get('name', ''),
            description=str(t.get('description', '') or ''),
            priority=t.get('priority', '0'),
            state=t.get('state', ''),
            assigned_to=t.get('user_ids', [None])[0] if t.get('user_ids') else None,
            created_date=t.get('create_date', ''),
            project_id=t.get('project_id') if isinstance(t.get('project_id'), list) else None,
            is_closed=t.get('is_closed'),
            is_todo=t.get('project_id') is False,
        )
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=400, detail=f"Odoo error: {e.faultString}")


@app.delete("/todos/{task_id}", tags=["Tasks"])
async def delete_todo(task_id: int, authorization: str = Header(None)):
    """🗑️ Delete a task"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        result = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'unlink', [[task_id]]
        )
        
        if not result:
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
        
        logger.info(f"✅ Task {task_id} deleted")
        return {"success": True, "message": f"Task {task_id} deleted"}
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=400, detail=f"Odoo error: {e.faultString}")


# ============================================================================
# CRM Leads endpoints
# ============================================================================

class LeadCreate(BaseModel):
    """Create a new CRM Lead"""
    name: str = Field(..., min_length=1, max_length=255, description="Lead name/opportunity title")
    contact_name: Optional[str] = Field(None, description="Contact person name")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    description: Optional[str] = Field(None, description="Notes/description")
    expected_revenue: Optional[float] = Field(None, description="Expected revenue")
    street: Optional[str] = Field(None, description="Street address")
    city: Optional[str] = Field(None, description="City")
    zip: Optional[str] = Field(None, description="Postal code")

class LeadResponse(BaseModel):
    """CRM Lead response"""
    id: int
    name: str
    contact_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    stage_id: Optional[list] = None
    expected_revenue: Optional[float] = None
    probability: Optional[float] = None
    create_date: Optional[str] = None


@app.post("/leads/", response_model=LeadResponse, tags=["Leads"])
async def create_lead(lead: LeadCreate, authorization: str = Header(None)):
    """
    🎯 Create a new CRM Lead
    
    Creates an opportunity in Odoo CRM module.
    """
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    vals = {
        'name': lead.name,
        'type': 'opportunity',  # or 'lead' for leads pipeline
    }
    
    # Add optional fields
    if lead.contact_name:
        vals['contact_name'] = lead.contact_name
    if lead.email:
        vals['email_from'] = lead.email
    if lead.phone:
        vals['phone'] = lead.phone
    if lead.description:
        vals['description'] = lead.description
    if lead.expected_revenue:
        vals['expected_revenue'] = lead.expected_revenue
    if lead.street:
        vals['street'] = lead.street
    if lead.city:
        vals['city'] = lead.city
    if lead.zip:
        vals['zip'] = lead.zip
    
    try:
        lead_id = models.execute_kw(
            ODOO_DB, uid, password,
            'crm.lead', 'create', [vals]
        )
        
        # Read back created lead
        leads = models.execute_kw(
            ODOO_DB, uid, password,
            'crm.lead', 'read', [[lead_id]],
            {'fields': ['id', 'name', 'contact_name', 'email_from', 'phone', 
                       'stage_id', 'expected_revenue', 'probability', 'create_date']}
        )
        
        if leads:
            l = leads[0]
            logger.info(f"✅ Lead created: {lead_id} - {lead.name}")
            return LeadResponse(
                id=l['id'],
                name=l['name'],
                contact_name=odoo_str(l.get('contact_name')),
                email=odoo_str(l.get('email_from')),
                phone=odoo_str(l.get('phone')),
                stage_id=l.get('stage_id') if isinstance(l.get('stage_id'), list) else None,
                expected_revenue=odoo_float(l.get('expected_revenue')),
                probability=odoo_float(l.get('probability')),
                create_date=odoo_str(l.get('create_date')) or ''
            )
        
        return LeadResponse(id=lead_id, name=lead.name)
    
    except xmlrpc.client.Fault as e:
        logger.error(f"❌ Odoo error creating lead: {e.faultString}")
        raise HTTPException(status_code=400, detail=f"Odoo error: {e.faultString}")


@app.get("/leads/", response_model=List[LeadResponse], tags=["Leads"])
async def search_leads(
    authorization: str = Header(None),
    name: Optional[str] = Query(None, description="Search by name"),
    limit: int = Query(20, le=100),
):
    """🔍 Search CRM Leads"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    domain = []
    if name:
        domain.append(('name', 'ilike', name))
    
    try:
        leads = models.execute_kw(
            ODOO_DB, uid, password,
            'crm.lead', 'search_read', [domain],
            {'fields': ['id', 'name', 'contact_name', 'email_from', 'phone',
                       'stage_id', 'expected_revenue', 'probability', 'create_date'],
             'limit': limit,
             'order': 'create_date desc'}
        )
        
        return [
            LeadResponse(
                id=l['id'],
                name=l['name'],
                contact_name=odoo_str(l.get('contact_name')),
                email=odoo_str(l.get('email_from')),
                phone=odoo_str(l.get('phone')),
                stage_id=l.get('stage_id') if isinstance(l.get('stage_id'), list) else None,
                expected_revenue=odoo_float(l.get('expected_revenue')),
                probability=odoo_float(l.get('probability')),
                create_date=odoo_str(l.get('create_date')) or ''
            )
            for l in leads
        ]
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=400, detail=f"Odoo error: {e.faultString}")


# ============================================================================
# Contacts (res.partner) endpoints
# ============================================================================

class ContactCreate(BaseModel):
    """Create a new Contact"""
    name: str = Field(..., min_length=1, max_length=255)
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    mobile: Optional[str] = Field(None, description="Mobile number")
    street: Optional[str] = Field(None, description="Street address")
    city: Optional[str] = Field(None, description="City")
    zip: Optional[str] = Field(None, description="Postal code")
    country_id: Optional[int] = Field(None, description="Country ID")
    is_company: bool = Field(False, description="True if company, False if individual")
    company_type: Optional[str] = Field("person", description="'person' or 'company'")
    comment: Optional[str] = Field(None, description="Internal notes")

class ContactResponse(BaseModel):
    """Contact response"""
    id: int
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    street: Optional[str] = None
    city: Optional[str] = None
    zip: Optional[str] = None
    country_id: Optional[list] = None
    is_company: bool = False
    create_date: Optional[str] = None
    
    @field_validator('email', 'phone', 'mobile', 'street', 'city', 'zip', 'create_date', mode='before')
    @classmethod
    def convert_false_to_none(cls, v):
        """Convert False to None for Odoo compatibility"""
        return None if v is False else v


@app.post("/contacts/", response_model=ContactResponse, tags=["Contacts"])
async def create_contact(contact: ContactCreate, authorization: str = Header(None)):
    """
    👤 Create a new Contact (res.partner)
    
    Creates a partner in Odoo - can be a person or company.
    """
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    vals = {
        'name': contact.name,
        'is_company': contact.is_company,
        'company_type': 'company' if contact.is_company else 'person',
    }
    
    if contact.email:
        vals['email'] = contact.email
    if contact.phone:
        vals['phone'] = contact.phone
    if contact.mobile:
        vals['mobile'] = contact.mobile
    if contact.street:
        vals['street'] = contact.street
    if contact.city:
        vals['city'] = contact.city
    if contact.zip:
        vals['zip'] = contact.zip
    if contact.country_id:
        vals['country_id'] = contact.country_id
    if contact.comment:
        vals['comment'] = contact.comment
    
    try:
        partner_id = models.execute_kw(
            ODOO_DB, uid, password,
            'res.partner', 'create', [vals]
        )
        
        partners = models.execute_kw(
            ODOO_DB, uid, password,
            'res.partner', 'read', [[partner_id]],
            {'fields': ['id', 'name', 'email', 'phone', 'mobile', 'street', 
                       'city', 'zip', 'country_id', 'is_company', 'create_date']}
        )
        
        if partners:
            p = partners[0]
            logger.info(f"✅ Contact created: {partner_id} - {contact.name}")
            return ContactResponse(
                id=p['id'],
                name=p['name'],
                email=odoo_str(p.get('email')),
                phone=odoo_str(p.get('phone')),
                mobile=odoo_str(p.get('mobile')),
                street=odoo_str(p.get('street')),
                city=odoo_str(p.get('city')),
                zip=odoo_str(p.get('zip')),
                country_id=odoo_list(p.get('country_id')),
                is_company=odoo_bool(p.get('is_company')),
                create_date=odoo_str(p.get('create_date'))
            )
        
        return ContactResponse(id=partner_id, name=contact.name)
    
    except xmlrpc.client.Fault as e:
        logger.error(f"❌ Odoo error creating contact: {e.faultString}")
        raise HTTPException(status_code=400, detail=f"Odoo error: {e.faultString}")


@app.get("/contacts/", response_model=List[ContactResponse], tags=["Contacts"])
async def search_contacts(
    authorization: str = Header(None),
    name: Optional[str] = Query(None, description="Search by name"),
    email: Optional[str] = Query(None, description="Search by email"),
    is_company: Optional[bool] = Query(None, description="Filter by company/person"),
    limit: int = Query(20, le=100),
):
    """🔍 Search Contacts"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    domain = []
    if name:
        domain.append(('name', 'ilike', name))
    if email:
        domain.append(('email', 'ilike', email))
    if is_company is not None:
        domain.append(('is_company', '=', is_company))
    
    try:
        partners = models.execute_kw(
            ODOO_DB, uid, password,
            'res.partner', 'search_read', [domain],
            {'fields': ['id', 'name', 'email', 'phone', 'mobile', 'street',
                       'city', 'zip', 'country_id', 'is_company', 'create_date'],
             'limit': limit,
             'order': 'name asc'}
        )
        
        return [
            ContactResponse(
                id=p['id'],
                name=p['name'],
                email=odoo_str(p.get('email')),
                phone=odoo_str(p.get('phone')),
                mobile=odoo_str(p.get('mobile')),
                street=odoo_str(p.get('street')),
                city=odoo_str(p.get('city')),
                zip=odoo_str(p.get('zip')),
                country_id=odoo_list(p.get('country_id')),
                is_company=odoo_bool(p.get('is_company')),
                create_date=odoo_str(p.get('create_date'))
            )
            for p in partners
        ]
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=400, detail=f"Odoo error: {e.faultString}")


@app.get("/contacts/{partner_id}", response_model=ContactResponse, tags=["Contacts"])
async def get_contact(partner_id: int, authorization: str = Header(None)):
    """📋 Get a specific contact by ID"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        partners = models.execute_kw(
            ODOO_DB, uid, password,
            'res.partner', 'read', [[partner_id]],
            {'fields': ['id', 'name', 'email', 'phone', 'mobile', 'street',
                       'city', 'zip', 'country_id', 'is_company', 'create_date']}
        )
        
        if not partners:
            raise HTTPException(status_code=404, detail=f"Contact {partner_id} not found")
        
        p = partners[0]
        return ContactResponse(
            id=p['id'],
            name=p['name'],
            email=odoo_str(p.get('email')),
            phone=odoo_str(p.get('phone')),
            mobile=odoo_str(p.get('mobile')),
            street=odoo_str(p.get('street')),
            city=odoo_str(p.get('city')),
            zip=odoo_str(p.get('zip')),
            country_id=odoo_list(p.get('country_id')),
            is_company=odoo_bool(p.get('is_company')),
            create_date=odoo_str(p.get('create_date'))
        )
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=400, detail=f"Odoo error: {e.faultString}")


# ============================================================================
# Users (res.users) endpoints
# ============================================================================

class UserResponse(BaseModel):
    """User response"""
    id: int
    name: str
    login: str
    email: Optional[str] = None
    active: bool = True
    partner_id: Optional[list] = None
    
    @field_validator('email', mode='before')
    @classmethod
    def convert_false_to_none(cls, v):
        """Convert False to None for Odoo compatibility"""
        return None if v is False else v


@app.get("/users/", response_model=List[UserResponse], tags=["Users"])
async def search_users(
    authorization: str = Header(None),
    name: Optional[str] = Query(None, description="Search by name"),
    login: Optional[str] = Query(None, description="Search by login"),
    active: bool = Query(True, description="Filter active users"),
    limit: int = Query(20, le=100),
):
    """🔍 Search Odoo Users"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    domain = [('active', '=', active)]
    if name:
        domain.append(('name', 'ilike', name))
    if login:
        domain.append(('login', 'ilike', login))
    
    try:
        users = models.execute_kw(
            ODOO_DB, uid, password,
            'res.users', 'search_read', [domain],
            {'fields': ['id', 'name', 'login', 'email', 'active', 'partner_id'],
             'limit': limit,
             'order': 'name asc'}
        )
        
        return [
            UserResponse(
                id=u['id'],
                name=u['name'],
                login=u['login'],
                email=u.get('email'),
                active=u.get('active', True),
                partner_id=u.get('partner_id') if isinstance(u.get('partner_id'), list) else None
            )
            for u in users
        ]
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=400, detail=f"Odoo error: {e.faultString}")


@app.get("/users/{user_id}", response_model=UserResponse, tags=["Users"])
async def get_user(user_id: int, authorization: str = Header(None)):
    """📋 Get a specific user by ID"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        users = models.execute_kw(
            ODOO_DB, uid, password,
            'res.users', 'read', [[user_id]],
            {'fields': ['id', 'name', 'login', 'email', 'active', 'partner_id']}
        )
        
        if not users:
            raise HTTPException(status_code=404, detail=f"User {user_id} not found")
        
        u = users[0]
        return UserResponse(
            id=u['id'],
            name=u['name'],
            login=u['login'],
            email=u.get('email'),
            active=u.get('active', True),
            partner_id=u.get('partner_id') if isinstance(u.get('partner_id'), list) else None
        )
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=400, detail=f"Odoo error: {e.faultString}")


# ============================================================================
# Additional endpoints for OpenWebUI compatibility
# ============================================================================

@app.get("/test/todos", tags=["Test"])
async def test_get_todos(limit: int = Query(5)):
    """Test endpoint (no auth) - For OpenWebUI testing"""
    try:
        common = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/common')
        models = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/object')
        
        uid = common.authenticate(ODOO_DB, "admin", ODOO_ADMIN_PASSWORD, {})
        if not uid:
            raise HTTPException(status_code=500, detail="Odoo auth failed")
        
        tasks = models.execute_kw(
            ODOO_DB, uid, ODOO_ADMIN_PASSWORD,
            'project.task', 'search_read', [[]],
            {'fields': ['id', 'name', 'state', 'user_ids'], 'limit': limit}
        )
        
        return tasks
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# 🚗 GARAGE MODULE - Gestion Véhicules & Interventions
# ============================================================================

# --- Modèles Véhicule ---
class VehicleCreate(BaseModel):
    """Créer un nouveau véhicule"""
    name: str = Field(..., description="Immatriculation ou nom du véhicule")
    brand: Optional[str] = Field(None, description="Marque (Peugeot, Renault, etc.)")
    model: Optional[str] = Field(None, description="Modèle (208, Clio, etc.)")
    year: Optional[int] = Field(None, description="Année de mise en circulation")
    vin: Optional[str] = Field(None, description="Numéro de châssis (VIN)")
    plate: Optional[str] = Field(None, description="Plaque d'immatriculation")
    owner_id: Optional[int] = Field(None, description="ID du propriétaire (res.partner)")
    color: Optional[str] = Field(None, description="Couleur du véhicule")
    fuel_type: Optional[str] = Field(None, description="Type de carburant (Diesel, Essence, Électrique)")
    mileage: Optional[float] = Field(None, description="Kilométrage actuel")
    notes: Optional[str] = Field(None, description="Notes supplémentaires")

class VehicleUpdate(BaseModel):
    """Mettre à jour un véhicule"""
    name: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    vin: Optional[str] = None
    plate: Optional[str] = None
    owner_id: Optional[int] = None
    color: Optional[str] = None
    fuel_type: Optional[str] = None
    mileage: Optional[float] = None
    notes: Optional[str] = None

class VehicleResponse(BaseModel):
    """Réponse véhicule"""
    id: int
    name: str
    brand: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    vin: Optional[str] = None
    plate: Optional[str] = None
    owner_id: Optional[int] = None
    owner_name: Optional[str] = None
    color: Optional[str] = None
    fuel_type: Optional[str] = None
    mileage: Optional[float] = None
    notes: Optional[str] = None
    create_date: Optional[str] = None
    write_date: Optional[str] = None

    @field_validator('brand', 'model', 'vin', 'plate', 'color', 'fuel_type', 'notes', 
                    'create_date', 'write_date', 'owner_name', mode='before')
    @classmethod
    def convert_false_to_none(cls, v):
        """Convert False to None for Odoo compatibility"""
        return None if v is False else v


# --- Modèles Intervention ---
class InterventionCreate(BaseModel):
    """Créer une intervention/réparation"""
    name: str = Field(..., description="Nom de l'intervention")
    vehicle_id: int = Field(..., description="ID du véhicule")
    description: Optional[str] = Field(None, description="Description détaillée")
    intervention_type: Optional[str] = Field("repair", description="Type: repair, maintenance, inspection")
    date_scheduled: Optional[str] = Field(None, description="Date prévue (YYYY-MM-DD)")
    date_done: Optional[str] = Field(None, description="Date réalisée (YYYY-MM-DD)")
    technician_id: Optional[int] = Field(None, description="ID du technicien (res.users)")
    mileage: Optional[float] = Field(None, description="Kilométrage lors de l'intervention")
    cost: Optional[float] = Field(None, description="Coût de l'intervention")
    status: Optional[str] = Field("draft", description="draft, in_progress, done, cancelled")
    notes: Optional[str] = Field(None, description="Notes techniques")

class InterventionUpdate(BaseModel):
    """Mettre à jour une intervention"""
    name: Optional[str] = None
    description: Optional[str] = None
    intervention_type: Optional[str] = None
    date_scheduled: Optional[str] = None
    date_done: Optional[str] = None
    technician_id: Optional[int] = None
    mileage: Optional[float] = None
    cost: Optional[float] = None
    status: Optional[str] = None
    notes: Optional[str] = None

class InterventionResponse(BaseModel):
    """Réponse intervention"""
    id: int
    name: str
    vehicle_id: int
    vehicle_name: Optional[str] = None
    description: Optional[str] = None
    intervention_type: Optional[str] = None
    date_scheduled: Optional[str] = None
    date_done: Optional[str] = None
    technician_id: Optional[int] = None
    technician_name: Optional[str] = None
    mileage: Optional[float] = None
    cost: Optional[float] = None
    status: Optional[str] = None
    notes: Optional[str] = None
    create_date: Optional[str] = None
    write_date: Optional[str] = None

    @field_validator('vehicle_name', 'description', 'intervention_type', 'date_scheduled',
                    'date_done', 'technician_name', 'notes', 'create_date', 'write_date', mode='before')
    @classmethod
    def convert_false_to_none(cls, v):
        """Convert False to None for Odoo compatibility"""
        return None if v is False else v


# ============================================================================
# 🚗 ENDPOINTS VÉHICULES
# ============================================================================

@app.post("/vehicles/", response_model=VehicleResponse, tags=["Garage"])
async def create_vehicle(vehicle: VehicleCreate, authorization: str = Header(None)):
    """
    🚗 Créer un nouveau véhicule dans Odoo
    
    Modèle: x_vehicle (custom model pour garage)
    """
    user_info = validate_api_key(authorization)
    
    try:
        # Connexion Odoo
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Préparer les données
        vehicle_data = {
            'name': vehicle.name,
        }
        
        # Ajouter les champs optionnels
        optional_fields = ['brand', 'model', 'year', 'vin', 'plate', 'owner_id', 
                          'color', 'fuel_type', 'mileage', 'notes']
        for field in optional_fields:
            value = getattr(vehicle, field)
            if value is not None:
                vehicle_data[f'x_{field}'] = value
        
        # Créer le véhicule
        vehicle_id = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_vehicle', 'create',
            [vehicle_data]
        )
        
        logger.info(f"✅ Véhicule créé: ID={vehicle_id}, name={vehicle.name}")
        
        # Récupérer le véhicule créé
        fields = ['id', 'name', 'x_brand', 'x_model', 'x_year', 'x_vin', 'x_plate',
                 'x_owner_id', 'x_color', 'x_fuel_type', 'x_mileage', 'x_notes',
                 'create_date', 'write_date']
        
        vehicle_record = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_vehicle', 'read',
            [vehicle_id], {'fields': fields}
        )[0]
        
        # Formater la réponse
        owner_name = None
        if vehicle_record.get('x_owner_id'):
            owner_id = vehicle_record['x_owner_id'][0] if isinstance(vehicle_record['x_owner_id'], list) else vehicle_record['x_owner_id']
            owner_name = vehicle_record['x_owner_id'][1] if isinstance(vehicle_record['x_owner_id'], list) else None
        
        return VehicleResponse(
            id=vehicle_record['id'],
            name=vehicle_record['name'],
            brand=vehicle_record.get('x_brand'),
            model=vehicle_record.get('x_model'),
            year=vehicle_record.get('x_year'),
            vin=vehicle_record.get('x_vin'),
            plate=vehicle_record.get('x_plate'),
            owner_id=vehicle_record.get('x_owner_id')[0] if isinstance(vehicle_record.get('x_owner_id'), list) else vehicle_record.get('x_owner_id'),
            owner_name=owner_name,
            color=vehicle_record.get('x_color'),
            fuel_type=vehicle_record.get('x_fuel_type'),
            mileage=vehicle_record.get('x_mileage'),
            notes=vehicle_record.get('x_notes'),
            create_date=vehicle_record.get('create_date'),
            write_date=vehicle_record.get('write_date')
        )
    
    except Exception as e:
        logger.error(f"❌ Erreur création véhicule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/vehicles/", response_model=List[VehicleResponse], tags=["Garage"])
async def list_vehicles(
    authorization: str = Header(None),
    owner_id: Optional[int] = Query(None, description="Filtrer par propriétaire"),
    brand: Optional[str] = Query(None, description="Filtrer par marque"),
    limit: int = Query(100, le=1000)
):
    """
    🚗 Lister tous les véhicules
    """
    user_info = validate_api_key(authorization)
    
    try:
        # Connexion Odoo
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Construire le domaine de recherche
        domain = []
        if owner_id:
            domain.append(('x_owner_id', '=', owner_id))
        if brand:
            domain.append(('x_brand', 'ilike', brand))
        
        # Rechercher les véhicules
        vehicle_ids = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_vehicle', 'search',
            [domain],
            {'limit': limit}
        )
        
        if not vehicle_ids:
            return []
        
        # Lire les données
        fields = ['id', 'name', 'x_brand', 'x_model', 'x_year', 'x_vin', 'x_plate',
                 'x_owner_id', 'x_color', 'x_fuel_type', 'x_mileage', 'x_notes',
                 'create_date', 'write_date']
        
        vehicles = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_vehicle', 'read',
            [vehicle_ids], {'fields': fields}
        )
        
        # Formater les réponses
        result = []
        for v in vehicles:
            owner_name = None
            owner_id_val = None
            if v.get('x_owner_id'):
                if isinstance(v['x_owner_id'], list):
                    owner_id_val = v['x_owner_id'][0]
                    owner_name = v['x_owner_id'][1]
                else:
                    owner_id_val = v['x_owner_id']
            
            result.append(VehicleResponse(
                id=v['id'],
                name=v['name'],
                brand=v.get('x_brand'),
                model=v.get('x_model'),
                year=v.get('x_year'),
                vin=v.get('x_vin'),
                plate=v.get('x_plate'),
                owner_id=owner_id_val,
                owner_name=owner_name,
                color=v.get('x_color'),
                fuel_type=v.get('x_fuel_type'),
                mileage=v.get('x_mileage'),
                notes=v.get('x_notes'),
                create_date=v.get('create_date'),
                write_date=v.get('write_date')
            ))
        
        return result
    
    except Exception as e:
        logger.error(f"❌ Erreur listage véhicules: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/vehicles/{vehicle_id}", response_model=VehicleResponse, tags=["Garage"])
async def get_vehicle(vehicle_id: int, authorization: str = Header(None)):
    """
    🚗 Récupérer un véhicule par ID
    """
    user_info = validate_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        fields = ['id', 'name', 'x_brand', 'x_model', 'x_year', 'x_vin', 'x_plate',
                 'x_owner_id', 'x_color', 'x_fuel_type', 'x_mileage', 'x_notes',
                 'create_date', 'write_date']
        
        vehicle = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_vehicle', 'read',
            [[vehicle_id]], {'fields': fields}
        )
        
        if not vehicle:
            raise HTTPException(status_code=404, detail=f"Véhicule {vehicle_id} non trouvé")
        
        v = vehicle[0]
        owner_name = None
        owner_id_val = None
        if v.get('x_owner_id'):
            if isinstance(v['x_owner_id'], list):
                owner_id_val = v['x_owner_id'][0]
                owner_name = v['x_owner_id'][1]
            else:
                owner_id_val = v['x_owner_id']
        
        return VehicleResponse(
            id=v['id'],
            name=v['name'],
            brand=v.get('x_brand'),
            model=v.get('x_model'),
            year=v.get('x_year'),
            vin=v.get('x_vin'),
            plate=v.get('x_plate'),
            owner_id=owner_id_val,
            owner_name=owner_name,
            color=v.get('x_color'),
            fuel_type=v.get('x_fuel_type'),
            mileage=v.get('x_mileage'),
            notes=v.get('x_notes'),
            create_date=v.get('create_date'),
            write_date=v.get('write_date')
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur récupération véhicule {vehicle_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/vehicles/{vehicle_id}", response_model=VehicleResponse, tags=["Garage"])
async def update_vehicle(vehicle_id: int, vehicle: VehicleUpdate, authorization: str = Header(None)):
    """
    🚗 Mettre à jour un véhicule
    """
    user_info = validate_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Préparer les données de mise à jour
        update_data = {}
        for field, value in vehicle.model_dump(exclude_unset=True).items():
            if value is not None:
                update_data[f'x_{field}' if field != 'name' else field] = value
        
        if not update_data:
            raise HTTPException(status_code=400, detail="Aucune donnée à mettre à jour")
        
        # Mettre à jour
        success = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_vehicle', 'write',
            [[vehicle_id], update_data]
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Échec mise à jour véhicule")
        
        logger.info(f"✅ Véhicule mis à jour: ID={vehicle_id}")
        
        # Récupérer le véhicule mis à jour
        return await get_vehicle(vehicle_id, authorization)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur mise à jour véhicule {vehicle_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/vehicles/{vehicle_id}", tags=["Garage"])
async def delete_vehicle(vehicle_id: int, authorization: str = Header(None)):
    """
    🚗 Supprimer un véhicule
    """
    user_info = validate_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        success = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_vehicle', 'unlink',
            [[vehicle_id]]
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Échec suppression véhicule")
        
        logger.info(f"✅ Véhicule supprimé: ID={vehicle_id}")
        return {"success": True, "message": f"Véhicule {vehicle_id} supprimé"}
    
    except Exception as e:
        logger.error(f"❌ Erreur suppression véhicule {vehicle_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# 🔧 ENDPOINTS INTERVENTIONS
# ============================================================================

@app.post("/interventions/", response_model=InterventionResponse, tags=["Garage"])
async def create_intervention(intervention: InterventionCreate, authorization: str = Header(None)):
    """
    🔧 Créer une nouvelle intervention/réparation
    
    Modèle: x_intervention (custom model pour garage)
    """
    user_info = validate_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Préparer les données
        intervention_data = {
            'name': intervention.name,
            'x_vehicle_id': intervention.vehicle_id,
        }
        
        # Ajouter les champs optionnels
        optional_fields = ['description', 'intervention_type', 'date_scheduled', 'date_done',
                          'technician_id', 'mileage', 'cost', 'status', 'notes']
        for field in optional_fields:
            value = getattr(intervention, field)
            if value is not None:
                intervention_data[f'x_{field}'] = value
        
        # Créer l'intervention
        intervention_id = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_intervention', 'create',
            [intervention_data]
        )
        
        logger.info(f"✅ Intervention créée: ID={intervention_id}, vehicle={intervention.vehicle_id}")
        
        # Récupérer l'intervention créée
        fields = ['id', 'name', 'x_vehicle_id', 'x_description', 'x_intervention_type',
                 'x_date_scheduled', 'x_date_done', 'x_technician_id', 'x_mileage',
                 'x_cost', 'x_status', 'x_notes', 'create_date', 'write_date']
        
        intervention_record = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_intervention', 'read',
            [intervention_id], {'fields': fields}
        )[0]
        
        # Formater la réponse
        vehicle_name = None
        vehicle_id_val = None
        if intervention_record.get('x_vehicle_id'):
            if isinstance(intervention_record['x_vehicle_id'], list):
                vehicle_id_val = intervention_record['x_vehicle_id'][0]
                vehicle_name = intervention_record['x_vehicle_id'][1]
            else:
                vehicle_id_val = intervention_record['x_vehicle_id']
        
        technician_name = None
        technician_id_val = None
        if intervention_record.get('x_technician_id'):
            if isinstance(intervention_record['x_technician_id'], list):
                technician_id_val = intervention_record['x_technician_id'][0]
                technician_name = intervention_record['x_technician_id'][1]
            else:
                technician_id_val = intervention_record['x_technician_id']
        
        return InterventionResponse(
            id=intervention_record['id'],
            name=intervention_record['name'],
            vehicle_id=vehicle_id_val,
            vehicle_name=vehicle_name,
            description=intervention_record.get('x_description'),
            intervention_type=intervention_record.get('x_intervention_type'),
            date_scheduled=intervention_record.get('x_date_scheduled'),
            date_done=intervention_record.get('x_date_done'),
            technician_id=technician_id_val,
            technician_name=technician_name,
            mileage=intervention_record.get('x_mileage'),
            cost=intervention_record.get('x_cost'),
            status=intervention_record.get('x_status'),
            notes=intervention_record.get('x_notes'),
            create_date=intervention_record.get('create_date'),
            write_date=intervention_record.get('write_date')
        )
    
    except Exception as e:
        logger.error(f"❌ Erreur création intervention: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/interventions/", response_model=List[InterventionResponse], tags=["Garage"])
async def list_interventions(
    authorization: str = Header(None),
    vehicle_id: Optional[int] = Query(None, description="Filtrer par véhicule"),
    status: Optional[str] = Query(None, description="Filtrer par statut"),
    technician_id: Optional[int] = Query(None, description="Filtrer par technicien"),
    limit: int = Query(100, le=1000)
):
    """
    🔧 Lister toutes les interventions
    """
    user_info = validate_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Construire le domaine de recherche
        domain = []
        if vehicle_id:
            domain.append(('x_vehicle_id', '=', vehicle_id))
        if status:
            domain.append(('x_status', '=', status))
        if technician_id:
            domain.append(('x_technician_id', '=', technician_id))
        
        # Rechercher les interventions
        intervention_ids = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_intervention', 'search',
            [domain],
            {'limit': limit, 'order': 'create_date desc'}
        )
        
        if not intervention_ids:
            return []
        
        # Lire les données
        fields = ['id', 'name', 'x_vehicle_id', 'x_description', 'x_intervention_type',
                 'x_date_scheduled', 'x_date_done', 'x_technician_id', 'x_mileage',
                 'x_cost', 'x_status', 'x_notes', 'create_date', 'write_date']
        
        interventions = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_intervention', 'read',
            [intervention_ids], {'fields': fields}
        )
        
        # Formater les réponses
        result = []
        for i in interventions:
            vehicle_name = None
            vehicle_id_val = None
            if i.get('x_vehicle_id'):
                if isinstance(i['x_vehicle_id'], list):
                    vehicle_id_val = i['x_vehicle_id'][0]
                    vehicle_name = i['x_vehicle_id'][1]
                else:
                    vehicle_id_val = i['x_vehicle_id']
            
            technician_name = None
            technician_id_val = None
            if i.get('x_technician_id'):
                if isinstance(i['x_technician_id'], list):
                    technician_id_val = i['x_technician_id'][0]
                    technician_name = i['x_technician_id'][1]
                else:
                    technician_id_val = i['x_technician_id']
            
            result.append(InterventionResponse(
                id=i['id'],
                name=i['name'],
                vehicle_id=vehicle_id_val,
                vehicle_name=vehicle_name,
                description=i.get('x_description'),
                intervention_type=i.get('x_intervention_type'),
                date_scheduled=i.get('x_date_scheduled'),
                date_done=i.get('x_date_done'),
                technician_id=technician_id_val,
                technician_name=technician_name,
                mileage=i.get('x_mileage'),
                cost=i.get('x_cost'),
                status=i.get('x_status'),
                notes=i.get('x_notes'),
                create_date=i.get('create_date'),
                write_date=i.get('write_date')
            ))
        
        return result
    
    except Exception as e:
        logger.error(f"❌ Erreur listage interventions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/interventions/{intervention_id}", response_model=InterventionResponse, tags=["Garage"])
async def get_intervention(intervention_id: int, authorization: str = Header(None)):
    """
    🔧 Récupérer une intervention par ID
    """
    user_info = validate_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        fields = ['id', 'name', 'x_vehicle_id', 'x_description', 'x_intervention_type',
                 'x_date_scheduled', 'x_date_done', 'x_technician_id', 'x_mileage',
                 'x_cost', 'x_status', 'x_notes', 'create_date', 'write_date']
        
        intervention = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_intervention', 'read',
            [[intervention_id]], {'fields': fields}
        )
        
        if not intervention:
            raise HTTPException(status_code=404, detail=f"Intervention {intervention_id} non trouvée")
        
        i = intervention[0]
        vehicle_name = None
        vehicle_id_val = None
        if i.get('x_vehicle_id'):
            if isinstance(i['x_vehicle_id'], list):
                vehicle_id_val = i['x_vehicle_id'][0]
                vehicle_name = i['x_vehicle_id'][1]
            else:
                vehicle_id_val = i['x_vehicle_id']
        
        technician_name = None
        technician_id_val = None
        if i.get('x_technician_id'):
            if isinstance(i['x_technician_id'], list):
                technician_id_val = i['x_technician_id'][0]
                technician_name = i['x_technician_id'][1]
            else:
                technician_id_val = i['x_technician_id']
        
        return InterventionResponse(
            id=i['id'],
            name=i['name'],
            vehicle_id=vehicle_id_val,
            vehicle_name=vehicle_name,
            description=i.get('x_description'),
            intervention_type=i.get('x_intervention_type'),
            date_scheduled=i.get('x_date_scheduled'),
            date_done=i.get('x_date_done'),
            technician_id=technician_id_val,
            technician_name=technician_name,
            mileage=i.get('x_mileage'),
            cost=i.get('x_cost'),
            status=i.get('x_status'),
            notes=i.get('x_notes'),
            create_date=i.get('create_date'),
            write_date=i.get('write_date')
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur récupération intervention {intervention_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/interventions/{intervention_id}", response_model=InterventionResponse, tags=["Garage"])
async def update_intervention(intervention_id: int, intervention: InterventionUpdate, authorization: str = Header(None)):
    """
    🔧 Mettre à jour une intervention
    """
    user_info = validate_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Préparer les données de mise à jour
        update_data = {}
        for field, value in intervention.model_dump(exclude_unset=True).items():
            if value is not None:
                update_data[f'x_{field}' if field != 'name' else field] = value
        
        if not update_data:
            raise HTTPException(status_code=400, detail="Aucune donnée à mettre à jour")
        
        # Mettre à jour
        success = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_intervention', 'write',
            [[intervention_id], update_data]
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Échec mise à jour intervention")
        
        logger.info(f"✅ Intervention mise à jour: ID={intervention_id}")
        
        # Récupérer l'intervention mise à jour
        return await get_intervention(intervention_id, authorization)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur mise à jour intervention {intervention_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/interventions/{intervention_id}", tags=["Garage"])
async def delete_intervention(intervention_id: int, authorization: str = Header(None)):
    """
    🔧 Supprimer une intervention
    """
    user_info = validate_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        success = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'x_intervention', 'unlink',
            [[intervention_id]]
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Échec suppression intervention")
        
        logger.info(f"✅ Intervention supprimée: ID={intervention_id}")
        return {"success": True, "message": f"Intervention {intervention_id} supprimée"}
    
    except Exception as e:
        logger.error(f"❌ Erreur suppression intervention {intervention_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# 📊 ENDPOINTS CRM OPPORTUNITÉS (amélioration)
# ============================================================================

@app.get("/opportunities/", response_model=List[LeadResponse], tags=["CRM"])
async def list_opportunities(
    authorization: str = Header(None),
    stage: Optional[str] = Query(None, description="Filtrer par étape"),
    partner_id: Optional[int] = Query(None, description="Filtrer par client"),
    type: str = Query("opportunity", description="Type: lead ou opportunity"),
    limit: int = Query(100, le=1000)
):
    """
    📊 Lister les opportunités CRM
    """
    user_info = validate_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Construire le domaine
        domain = [('type', '=', type)]
        if stage:
            domain.append(('stage_id.name', 'ilike', stage))
        if partner_id:
            domain.append(('partner_id', '=', partner_id))
        
        # Rechercher
        lead_ids = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'crm.lead', 'search',
            [domain],
            {'limit': limit, 'order': 'create_date desc'}
        )
        
        if not lead_ids:
            return []
        
        # Lire les données
        fields = ['id', 'name', 'partner_id', 'email_from', 'phone', 'type',
                 'expected_revenue', 'probability', 'stage_id', 'user_id',
                 'description', 'create_date', 'write_date']
        
        leads = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'crm.lead', 'read',
            [lead_ids], {'fields': fields}
        )
        
        # Formater
        result = []
        for lead in leads:
            result.append(LeadResponse(
                id=lead['id'],
                name=lead['name'],
                partner_id=lead['partner_id'][0] if lead.get('partner_id') else None,
                partner_name=lead['partner_id'][1] if lead.get('partner_id') and isinstance(lead['partner_id'], list) else None,
                email_from=lead.get('email_from'),
                phone=lead.get('phone'),
                type=lead.get('type'),
                expected_revenue=lead.get('expected_revenue'),
                probability=lead.get('probability'),
                stage_id=lead['stage_id'][0] if lead.get('stage_id') else None,
                stage_name=lead['stage_id'][1] if lead.get('stage_id') and isinstance(lead['stage_id'], list) else None,
                user_id=lead['user_id'][0] if lead.get('user_id') else None,
                description=lead.get('description'),
                create_date=lead.get('create_date'),
                write_date=lead.get('write_date')
            ))
        
        return result
    
    except Exception as e:
        logger.error(f"❌ Erreur listage opportunités: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/opportunities/{opportunity_id}", response_model=LeadResponse, tags=["CRM"])
async def get_opportunity(opportunity_id: int, authorization: str = Header(None)):
    """
    📊 Récupérer une opportunité par ID
    """
    user_info = validate_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        fields = ['id', 'name', 'partner_id', 'email_from', 'phone', 'type',
                 'expected_revenue', 'probability', 'stage_id', 'user_id',
                 'description', 'create_date', 'write_date']
        
        lead = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'crm.lead', 'read',
            [[opportunity_id]], {'fields': fields}
        )
        
        if not lead:
            raise HTTPException(status_code=404, detail=f"Opportunité {opportunity_id} non trouvée")
        
        lead = lead[0]
        return LeadResponse(
            id=lead['id'],
            name=lead['name'],
            partner_id=lead['partner_id'][0] if lead.get('partner_id') else None,
            partner_name=lead['partner_id'][1] if lead.get('partner_id') and isinstance(lead['partner_id'], list) else None,
            email_from=lead.get('email_from'),
            phone=lead.get('phone'),
            type=lead.get('type'),
            expected_revenue=lead.get('expected_revenue'),
            probability=lead.get('probability'),
            stage_id=lead['stage_id'][0] if lead.get('stage_id') else None,
            stage_name=lead['stage_id'][1] if lead.get('stage_id') and isinstance(lead['stage_id'], list) else None,
            user_id=lead['user_id'][0] if lead.get('user_id') else None,
            description=lead.get('description'),
            create_date=lead.get('create_date'),
            write_date=lead.get('write_date')
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur récupération opportunité {opportunity_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("API_PORT", 8005))
    uvicorn.run(app, host="0.0.0.0", port=port)
