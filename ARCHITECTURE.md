# 🏗️ Architecture - Odoo API

**Design Philosophy**: Modular, Scalable, AI-Ready

---

## 📊 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         AI Agents / Clients                      │
│         (OpenWebUI, LangChain, AutoGPT, Custom Apps)            │
└────────────────────────────┬────────────────────────────────────┘
                             │ Bearer Token Auth
                             │ REST/JSON
┌────────────────────────────▼────────────────────────────────────┐
│                      FastAPI Application                         │
│  ┌────────────────┐  ┌────────────────┐  ┌─────────────────┐   │
│  │  main.py       │  │  core/         │  │  Dynamic Router │   │
│  │  (Entrypoint)  │  │  (Auth/Utils)  │  │  Loading        │   │
│  └────────────────┘  └────────────────┘  └─────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              Routers (Conditionally Loaded)              │   │
│  │  /garage  /btp  /leads  /tasks  /contacts  /openai      │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              Pydantic Models (Type Safety)               │   │
│  │  garage.py  btp.py  crm.py  tasks.py  contacts.py       │   │
│  └──────────────────────────────────────────────────────────┘   │
└────────────────────────────┬────────────────────────────────────┘
                             │ XML-RPC
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                       Odoo 18.0 Server                           │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  Modules: base, crm, project, garage_simple, btp_chantiers│ │
│  └────────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                PostgreSQL Database                          │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🧩 Component Breakdown

### 1. Core Layer (`core/`)

**Purpose**: Centralized authentication, utilities, and Odoo connection management.

#### `core/auth.py`
```python
# Functions:
- load_api_keys() → dict              # Load API keys from .env
- verify_api_key(token) → dict        # Validate Bearer token
- get_credentials(api_key) → dict     # Get Odoo credentials for key
```

**Design Decision**: Single API key maps to Odoo admin credentials (currently). Future: multi-user API keys.

#### `core/odoo_utils.py`
```python
# Functions:
- get_odoo_connection(creds) → (common, models, uid, password)
- odoo_str(value) → Optional[str]     # Type coercion helpers
- odoo_list(value) → Optional[list]
- odoo_bool(value) → bool
- odoo_float(value) → Optional[float]
- fetch_user_details(models, uid, password, user_ids) → dict
```

**Why XML-RPC?** 
- Odoo's native protocol (stable, well-documented)
- No additional Odoo modules required
- Works across all Odoo versions (8.0+)

#### `core/module_checker.py`
```python
# Functions:
- get_installed_modules() → List[str]   # Query Odoo for installed modules
- get_available_routers() → List[str]   # Map modules to available routers
```

**Dynamic Loading**: Only include routers if corresponding Odoo module is installed.

---

### 2. Models Layer (`models/`)

**Purpose**: Pydantic models for request/response validation and OpenAPI documentation.

#### Model Structure
```python
# Example: models/garage.py
class VehicleCreate(BaseModel):
    """Request model for creating a vehicle"""
    license_plate: str
    brand: Optional[str] = None
    model: Optional[str] = None
    vin: Optional[str] = None

class VehicleResponse(BaseModel):
    """Response model with full vehicle details"""
    id: int
    license_plate: str
    brand: Optional[str] = None
    owner_id: Optional[int] = None
    owner_name: Optional[str] = None
```

**Benefits:**
- ✅ Automatic request validation
- ✅ Type safety (IDE autocomplete)
- ✅ OpenAPI schema generation
- ✅ Clear API contracts

**Models by Domain:**
- `garage.py`: VehicleCreate, VehicleUpdate, VehicleResponse, InterventionCreate, etc.
- `btp.py`: ChantierCreate, ChantierResponse, etc.
- `crm.py`: LeadCreate, LeadResponse, OpportunityCreate, etc.
- `tasks.py`: TaskCreate, TaskUpdate, TaskResponse
- `contacts.py`: ContactCreate, ContactResponse
- `users.py`: UserResponse
- `openai_tools.py`: QuotationRequest, QuotationResponse

---

### 3. Routers Layer (`routers/`)

**Purpose**: Domain-specific FastAPI routers (conditionally loaded).

#### Router Loading Mechanism
```python
# In main.py
installed_modules = get_installed_modules()
available_routers = get_available_routers()

# Conditional inclusion
if 'garage_simple' in installed_modules and 'garage' in available_routers:
    from routers import garage
    app.include_router(garage.router, prefix="/garage", tags=["Garage"])
```

**Why Conditional?**
- ❌ Prevents 404 errors for unavailable features
- ✅ Clean OpenAPI spec (only shows available endpoints)
- ✅ Faster startup (no loading unused routers)
- ✅ Better error messages ("Module not installed" vs generic 404)

#### Router Pattern
```python
# routers/garage.py
from fastapi import APIRouter, Depends, HTTPException
from core.auth import verify_api_key
from core.odoo_utils import get_odoo_connection
from models.garage import VehicleCreate, VehicleResponse

router = APIRouter()

@router.get("/vehicles", response_model=List[VehicleResponse])
async def list_vehicles(
    credentials: dict = Depends(verify_api_key),
    limit: int = 50
):
    """List all vehicles"""
    common, models, uid, password = get_odoo_connection(credentials)
    # ... Odoo XML-RPC calls ...
    return vehicles
```

**Key Features:**
- Dependency injection (`Depends(verify_api_key)`)
- Type-safe responses (`response_model`)
- Automatic OpenAPI docs
- Error handling (HTTPException)

---

### 4. Main Application (`main.py`)

**Purpose**: FastAPI app initialization, router orchestration, OpenAPI customization.

#### Key Components

##### 4.1 Dynamic OpenAPI Generation
```python
def custom_openapi():
    """Generate OpenAPI spec with only available routes"""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="Odoo API - Modular Facade",
        version="3.0.0-modular",
        routes=app.routes,
    )
    
    # Custom tags based on installed modules
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi
```

##### 4.2 Health Check Endpoint
```python
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check with system information.
    Returns installed Odoo modules and loaded routers.
    """
    return {
        "status": "healthy",
        "version": "3.0.0-modular",
        "odoo_url": ODOO_URL,
        "odoo_db": ODOO_DB,
        "installed_modules": get_installed_modules(),
        "loaded_routers": get_available_routers()
    }
```

##### 4.3 CORS Configuration
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## 🔐 Authentication Flow

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │ 1. Request with Authorization: Bearer <API_KEY>
       ▼
┌─────────────────────┐
│  verify_api_key()   │ ◄─── Depends injection in router
│  (core/auth.py)     │
└──────┬──────────────┘
       │ 2. Load API keys from .env
       │ 3. Validate token
       │
       ├──❌ Invalid → HTTPException 401
       │
       ├──✅ Valid → Return credentials dict
       ▼
┌─────────────────────┐
│  Router function    │
│  (routers/*.py)     │
└──────┬──────────────┘
       │ 4. Get Odoo connection with credentials
       │ 5. Execute Odoo XML-RPC calls
       │ 6. Return response
       ▼
┌─────────────┐
│   Client    │
└─────────────┘
```

**Security Considerations:**
- ✅ Bearer tokens in Authorization header
- ✅ API keys stored in `.env` (not in code)
- ✅ `.env` in `.gitignore` (never committed)
- ⚠️ Current: Single API key → admin credentials
- 🔮 Future: Multi-user API keys with role-based access

---

## 🔄 Request/Response Flow

### Example: Create Vehicle

```
1. Client Request
   POST /garage/vehicles
   Authorization: Bearer <API_KEY>
   {
     "license_plate": "1-ABC-123",
     "brand": "Toyota",
     "model": "Corolla"
   }

2. FastAPI Router (routers/garage.py)
   - verify_api_key() validates token
   - Pydantic validates request body (VehicleCreate)
   - Get Odoo connection
   
3. Odoo XML-RPC Call
   models.execute_kw(
     db, uid, password,
     'maintenance.equipment',  # Odoo model
     'create',                 # Method
     [{
       'name': '1-ABC-123',
       'x_vehicle_brand': 'Toyota',
       'x_vehicle_model': 'Corolla'
     }]
   )
   
4. Odoo Response
   → vehicle_id = 42
   
5. API Response (VehicleResponse)
   {
     "id": 42,
     "license_plate": "1-ABC-123",
     "brand": "Toyota",
     "model": "Corolla",
     "owner_id": null,
     "owner_name": null
   }
```

---

## 📦 Module Mapping

| Odoo Module | Router | Models | Endpoints |
|-------------|--------|--------|-----------|
| `base` | `contacts.py` | `contacts.py`, `users.py` | `/contacts/*`, `/users` |
| `project` | `tasks.py` | `tasks.py` | `/tasks/*` |
| `crm` | `crm.py` | `crm.py` | `/leads/*` |
| `garage_simple` | `garage.py` | `garage.py` | `/garage/*` |
| `btp_chantiers` | `btp.py` | `btp.py` | `/btp/*` |
| `sale_management` | `openai_tools.py` | `openai_tools.py` | `/openai/*` |

**Dynamic Loading Logic:**
```python
MODULE_TO_ROUTER = {
    'garage_simple': 'garage',
    'btp_chantiers': 'btp',
    'crm': 'crm',
    'project': 'tasks',
    'sale_management': 'openai_tools'
}
```

---

## 🧪 Testing Architecture

### Test Structure
```
test_odoo_api/
├── conftest.py                  # Shared fixtures
├── test_api_endpoints.py        # Core endpoints (health, auth)
├── test_garage_vehicles.py      # Garage vehicles CRUD
├── test_garage_interventions.py # Garage interventions CRUD
├── test_garage_crm.py           # CRM integration
├── test_task_crud.py            # Tasks CRUD
├── test_user_crud.py            # Users management
├── test_offer_crud.py           # Offers/quotations
└── README.md                    # Test documentation
```

### Fixtures (`conftest.py`)
```python
@pytest.fixture
def api_headers():
    """Return auth headers for API requests"""
    return {"Authorization": f"Bearer {API_KEY}"}

@pytest.fixture
def odoo_connection():
    """Return authenticated Odoo connection"""
    # ... XML-RPC setup ...
```

### Test Pattern
```python
def test_create_vehicle(api_headers, cleanup_vehicles):
    """Test vehicle creation"""
    payload = {
        "license_plate": "TEST-123",
        "brand": "Test Brand"
    }
    
    response = requests.post(
        f"{API_URL}/garage/vehicles",
        json=payload,
        headers=api_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["license_plate"] == "TEST-123"
    
    cleanup_vehicles.append(data["id"])
```

---

## 🐳 Deployment Architecture

### Docker Container
```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Health check
HEALTHCHECK --interval=30s --timeout=3s \
  CMD curl -f http://localhost:8005/health || exit 1

# Run
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8005"]
```

### Production Considerations
- ✅ Use `--workers 4` for uvicorn (CPU cores)
- ✅ Reverse proxy (nginx/traefik) for HTTPS
- ✅ Rate limiting (nginx, cloudflare)
- ✅ API key rotation policy
- ✅ Logging to external service (ELK, Datadog)
- ✅ Monitoring (Prometheus, Grafana)

---

## 🔮 Future Enhancements

### 1. Multi-User API Keys
```python
# .env
API_KEYS = {
    "key1": {"user": "admin", "roles": ["admin"]},
    "key2": {"user": "user1", "roles": ["read_only"]},
}
```

### 2. WebSocket Support
```python
@app.websocket("/ws/tasks")
async def websocket_tasks(websocket: WebSocket):
    """Real-time task updates"""
    # ... WebSocket logic ...
```

### 3. GraphQL API
```python
import strawberry
from strawberry.fastapi import GraphQLRouter

@strawberry.type
class Vehicle:
    id: int
    license_plate: str
```

### 4. Caching Layer
```python
from fastapi_cache import FastAPICache
from fastapi_cache.backends.redis import RedisBackend

# Cache expensive Odoo queries
@cache(expire=60)
async def get_vehicles():
    # ... Odoo call ...
```

### 5. Rate Limiting
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.get("/tasks")
@limiter.limit("100/minute")
async def list_tasks():
    # ...
```

---

## 📊 Performance Considerations

### Current Performance
- **Startup Time**: ~1-2 seconds (dynamic router loading)
- **Request Latency**: 50-200ms (depends on Odoo query complexity)
- **Throughput**: ~100 req/s (single worker, no caching)

### Optimization Strategies
1. **Connection Pooling**: Reuse XML-RPC connections
2. **Query Optimization**: Limit fields returned from Odoo
3. **Caching**: Redis for frequently accessed data
4. **Async**: Use `asyncio` for parallel Odoo calls
5. **Batch Operations**: Reduce XML-RPC round-trips

---

## 🤝 Contributing to Architecture

When adding new features:

1. **New Domain?** Create:
   - `models/new_domain.py` (Pydantic models)
   - `routers/new_domain.py` (FastAPI router)
   - Update `MODULE_TO_ROUTER` in `main.py`

2. **New Utility?** Add to `core/`:
   - `core/cache.py` for caching
   - `core/webhooks.py` for webhooks

3. **Update Tests**: Add `test_new_domain.py`

4. **Document**: Update this file + README.md

---

## 📚 References

- **FastAPI Docs**: https://fastapi.tiangolo.com/
- **Odoo XML-RPC**: https://www.odoo.com/documentation/18.0/developer/misc/api/odoo.html
- **Pydantic Docs**: https://docs.pydantic.dev/
- **OpenAPI Spec**: https://swagger.io/specification/

---

**Questions?** Open an issue on GitHub: [github.com/FDHConsulting/odoo-api/issues](https://github.com/FDHConsulting/odoo-api/issues)
