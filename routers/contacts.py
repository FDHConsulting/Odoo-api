"""
Contacts Router - Partners and Users management
Requires: base Odoo module (always installed)
"""
import logging
import xmlrpc.client
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Header, Query

from core import verify_api_key, get_odoo_connection, odoo_str, odoo_list, odoo_bool, ODOO_DB
from models.contacts import ContactCreate, ContactResponse
from models.users import UserResponse

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# CONTACTS (res.partner) ENDPOINTS
# ============================================================================

@router.post("/contacts/", response_model=ContactResponse, tags=["Contacts"])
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


@router.get("/contacts/", response_model=List[ContactResponse], tags=["Contacts"])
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


@router.get("/contacts/{partner_id}", response_model=ContactResponse, tags=["Contacts"])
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
# USERS (res.users) ENDPOINTS
# ============================================================================

@router.get("/users/", response_model=List[UserResponse], tags=["Users"])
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


@router.get("/users/{user_id}", response_model=UserResponse, tags=["Users"])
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
