"""
CRM Router - Leads and Opportunities management
Requires: crm Odoo module
"""
import logging
import xmlrpc.client
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Header, Query

from core import verify_api_key, get_odoo_connection, odoo_str, odoo_float, ODOO_DB
from models.crm import LeadCreate, LeadResponse

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# CRM LEADS ENDPOINTS
# ============================================================================

@router.post("/leads/", response_model=LeadResponse, tags=["Leads"])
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


@router.get("/leads/", response_model=List[LeadResponse], tags=["Leads"])
async def search_leads(
    authorization: str = Header(None),
    name: Optional[str] = Query(None, description="Search by opportunity name"),
    contact_name: Optional[str] = Query(None, description="WHO: Search by contact name (partial match)"),
    contact_email: Optional[str] = Query(None, description="WHO: Search by contact email"),
    user_id: Optional[int] = Query(None, description="WHO: Filter by salesperson ID"),
    user_name: Optional[str] = Query(None, description="WHO: Filter by salesperson name (partial match)"),
    stage_id: Optional[int] = Query(None, description="WHAT: Filter by pipeline stage ID"),
    expected_revenue_min: Optional[float] = Query(None, description="WHAT: Filter by minimum expected revenue (€)"),
    expected_revenue_max: Optional[float] = Query(None, description="WHAT: Filter by maximum expected revenue (€)"),
    limit: int = Query(20, le=100),
):
    """
    🔍 Search CRM Leads
    
    🎯 Recherche WHO/WHEN/WHAT:
    - WHO: Chercher par contact (contact_name, contact_email), vendeur (user_name)
    - WHAT: Filtrer par stage pipeline (stage_id), revenu attendu (expected_revenue)
    """
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    domain = []
    
    # Opportunity name
    if name:
        domain.append(('name', 'ilike', name))
    
    # WHO: Contact filters
    if contact_name:
        domain.append(('contact_name', 'ilike', contact_name))
    
    if contact_email:
        domain.append(('email_from', 'ilike', contact_email))
    
    # WHO: Salesperson by ID
    if user_id:
        domain.append(('user_id', '=', user_id))
    
    # WHO: Salesperson by name
    if user_name:
        user_ids = models.execute_kw(
            ODOO_DB, uid, password,
            'res.users', 'search',
            [[('name', 'ilike', user_name)]]
        )
        if user_ids:
            domain.append(('user_id', 'in', user_ids))
        else:
            return []  # No user found
    
    # WHAT: Stage filter
    if stage_id:
        domain.append(('stage_id', '=', stage_id))
    
    # WHAT: Expected revenue range
    if expected_revenue_min:
        domain.append(('expected_revenue', '>=', expected_revenue_min))
    
    if expected_revenue_max:
        domain.append(('expected_revenue', '<=', expected_revenue_max))
    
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
        logger.error(f"❌ Erreur listage leads: {e.faultString}")
        return []
    except Exception as e:
        logger.error(f"❌ Erreur inattendue lors du listage leads: {str(e)}")
        return []
