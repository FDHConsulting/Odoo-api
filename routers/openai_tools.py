"""
OpenAI Tools Router - OpenAI Tool Calling endpoints
Requires: sale_management Odoo module
"""
import logging
import xmlrpc.client
from typing import Dict, Any

from fastapi import APIRouter, HTTPException, Header

from core import verify_api_key, ODOO_URL, ODOO_DB
from models.openai_tools import (
    ToolCallRequest,
    QuotationResponse,
    PartnerResponse
)

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# OPENAI TOOL CALLING ENDPOINTS
# ============================================================================

@router.get("/tools", tags=["OpenAI Tools"])
async def list_available_tools(authorization: str = Header(None)):
    """
    📋 Liste des outils disponibles pour OpenAI Tool Calling
    
    Retourne la liste complète des outils (tools) compatibles avec l'API OpenAI Chat Completions.
    Ces définitions peuvent être directement passées au paramètre `tools` de l'API.
    
    Compatible avec: OpenAI GPT-4, GPT-3.5-turbo, Azure OpenAI, etc.
    """
    verify_api_key(authorization)  # Vérifier auth mais pas besoin de connexion Odoo
    
    tools = [
        {
            "type": "function",
            "function": {
                "name": "get_recent_quotations",
                "description": "Récupère les devis récents créés dans Odoo. Permet de consulter les opportunités commerciales en cours.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "limit": {
                            "type": "integer",
                            "description": "Nombre maximum de devis à récupérer (par défaut: 10)",
                            "default": 10
                        },
                        "state": {
                            "type": "string",
                            "enum": ["draft", "sent", "sale", "done", "cancel"],
                            "description": "Filtrer par état du devis: draft (brouillon), sent (envoyé), sale (bon de commande), done (verrouillé), cancel (annulé)"
                        }
                    },
                    "required": []
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "search_partners",
                "description": "Recherche des partenaires/clients dans Odoo par nom, email ou ville. Utile pour retrouver les coordonnées d'un client.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "Rechercher par nom (partiel accepté)"
                        },
                        "email": {
                            "type": "string",
                            "description": "Rechercher par email"
                        },
                        "city": {
                            "type": "string",
                            "description": "Filtrer par ville"
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Nombre maximum de résultats (par défaut: 10)",
                            "default": 10
                        }
                    },
                    "required": []
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_partner_quotations",
                "description": "Récupère tous les devis d'un client spécifique. Permet de voir l'historique commercial d'un partenaire.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "partner_id": {
                            "type": "integer",
                            "description": "ID du partenaire/client dans Odoo"
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Nombre maximum de devis (par défaut: 20)",
                            "default": 20
                        }
                    },
                    "required": ["partner_id"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_quotation_details",
                "description": "Récupère les détails complets d'un devis spécifique (lignes de commande, montants, état). Indispensable pour consulter le contenu précis d'une offre commerciale.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "quotation_id": {
                            "type": "integer",
                            "description": "ID du devis dans Odoo (sale.order)"
                        }
                    },
                    "required": ["quotation_id"]
                }
            }
        }
    ]
    
    return {
        "tools": tools,
        "total": len(tools),
        "usage": "Passez ce tableau au paramètre 'tools' de l'API OpenAI Chat Completions"
    }


@router.post("/tools/call", tags=["OpenAI Tools"])
async def call_tool(request: ToolCallRequest, authorization: str = Header(None)):
    """
    🔧 Exécute un outil OpenAI Tool Calling
    
    Endpoint unifié pour exécuter n'importe quel outil défini dans /tools.
    Compatible avec le format de réponse OpenAI Tool Calling.
    
    Le format attendu est:
    ```json
    {
        "function": {
            "name": "get_recent_quotations",
            "arguments": {"limit": 5}
        }
    }
    ```
    """
    user_info = verify_api_key(authorization)
    
    function_name = request.function.name
    arguments = request.function.arguments
    
    logger.info(f"🔧 Tool call: {function_name} with args: {arguments}")
    
    try:
        # Router les appels vers les bonnes fonctions
        if function_name == "get_recent_quotations":
            return await _get_recent_quotations(user_info, arguments)
        
        elif function_name == "search_partners":
            return await _search_partners(user_info, arguments)
        
        elif function_name == "get_partner_quotations":
            return await _get_partner_quotations(user_info, arguments)
        
        elif function_name == "get_quotation_details":
            return await _get_quotation_details(user_info, arguments)
        
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown tool: {function_name}. Available: get_recent_quotations, search_partners, get_partner_quotations, get_quotation_details"
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error calling tool {function_name}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# INTERNAL TOOL FUNCTIONS
# ============================================================================

async def _get_recent_quotations(user_info: dict, args: Dict[str, Any]):
    """Récupère les devis récents"""
    limit = args.get('limit', 10)
    state = args.get('state')
    
    common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
    uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
    
    if not uid:
        raise HTTPException(status_code=401, detail="Authentication failed")
    
    models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
    
    domain = []
    if state:
        domain.append(('state', '=', state))
    
    quotations = models.execute_kw(
        ODOO_DB, uid, user_info["password"],
        'sale.order', 'search_read',
        [domain],
        {
            'fields': ['id', 'name', 'partner_id', 'amount_total', 'state', 'date_order', 'write_date'],
            'limit': limit,
            'order': 'date_order desc'
        }
    )
    
    result = []
    for q in quotations:
        partner_id = None
        partner_name = None
        if q.get('partner_id'):
            if isinstance(q['partner_id'], list):
                partner_id = q['partner_id'][0]
                partner_name = q['partner_id'][1]
            else:
                partner_id = q['partner_id']
        
        result.append(QuotationResponse(
            id=q['id'],
            name=q.get('name', ''),
            partner_id=partner_id,
            partner_name=partner_name,
            amount_total=q.get('amount_total'),
            state=q.get('state'),
            date_order=q.get('date_order'),
            write_date=q.get('write_date')
        ))
    
    return {"quotations": result, "total": len(result)}


async def _search_partners(user_info: dict, args: Dict[str, Any]):
    """Recherche des partenaires"""
    name = args.get('name')
    email = args.get('email')
    city = args.get('city')
    limit = args.get('limit', 10)
    
    common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
    uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
    
    if not uid:
        raise HTTPException(status_code=401, detail="Authentication failed")
    
    models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
    
    domain = []
    if name:
        domain.append(('name', 'ilike', name))
    if email:
        domain.append(('email', 'ilike', email))
    if city:
        domain.append(('city', 'ilike', city))
    
    partners = models.execute_kw(
        ODOO_DB, uid, user_info["password"],
        'res.partner', 'search_read',
        [domain],
        {
            'fields': ['id', 'name', 'email', 'phone', 'mobile', 'is_company', 'city', 'country_id'],
            'limit': limit,
            'order': 'name asc'
        }
    )
    
    result = []
    for p in partners:
        country_name = None
        if p.get('country_id') and isinstance(p['country_id'], list):
            country_name = p['country_id'][1]
        
        result.append(PartnerResponse(
            id=p['id'],
            name=p.get('name', ''),
            email=p.get('email') if p.get('email') else None,
            phone=p.get('phone') if p.get('phone') else None,
            mobile=p.get('mobile') if p.get('mobile') else None,
            is_company=p.get('is_company', False),
            city=p.get('city') if p.get('city') else None,
            country_name=country_name
        ))
    
    return {"partners": result, "total": len(result)}


async def _get_partner_quotations(user_info: dict, args: Dict[str, Any]):
    """Récupère les devis d'un partenaire"""
    partner_id = args.get('partner_id')
    limit = args.get('limit', 20)
    
    if not partner_id:
        raise HTTPException(status_code=400, detail="partner_id is required")
    
    common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
    uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
    
    if not uid:
        raise HTTPException(status_code=401, detail="Authentication failed")
    
    models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
    
    quotations = models.execute_kw(
        ODOO_DB, uid, user_info["password"],
        'sale.order', 'search_read',
        [[('partner_id', '=', partner_id)]],
        {
            'fields': ['id', 'name', 'partner_id', 'amount_total', 'state', 'date_order', 'write_date'],
            'limit': limit,
            'order': 'date_order desc'
        }
    )
    
    result = []
    for q in quotations:
        partner_id_val = None
        partner_name = None
        if q.get('partner_id'):
            if isinstance(q['partner_id'], list):
                partner_id_val = q['partner_id'][0]
                partner_name = q['partner_id'][1]
            else:
                partner_id_val = q['partner_id']
        
        result.append(QuotationResponse(
            id=q['id'],
            name=q.get('name', ''),
            partner_id=partner_id_val,
            partner_name=partner_name,
            amount_total=q.get('amount_total'),
            state=q.get('state'),
            date_order=q.get('date_order'),
            write_date=q.get('write_date')
        ))
    
    return {"quotations": result, "total": len(result), "partner_id": partner_id}


async def _get_quotation_details(user_info: dict, args: Dict[str, Any]):
    """Récupère les détails d'un devis"""
    quotation_id = args.get('quotation_id')
    
    if not quotation_id:
        raise HTTPException(status_code=400, detail="quotation_id is required")
    
    common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
    uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
    
    if not uid:
        raise HTTPException(status_code=401, detail="Authentication failed")
    
    models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
    
    # Récupérer le devis
    quotations = models.execute_kw(
        ODOO_DB, uid, user_info["password"],
        'sale.order', 'read',
        [[quotation_id]],
        {
            'fields': ['id', 'name', 'partner_id', 'amount_total', 'amount_untaxed', 
                      'amount_tax', 'state', 'date_order', 'write_date', 'order_line']
        }
    )
    
    if not quotations:
        raise HTTPException(status_code=404, detail=f"Quotation {quotation_id} not found")
    
    q = quotations[0]
    
    # Récupérer les lignes de commande
    order_lines = []
    if q.get('order_line'):
        lines = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'sale.order.line', 'read',
            [q['order_line']],
            {'fields': ['id', 'product_id', 'name', 'product_uom_qty', 'price_unit', 'price_subtotal']}
        )
        
        for line in lines:
            product_name = None
            if line.get('product_id') and isinstance(line['product_id'], list):
                product_name = line['product_id'][1]
            
            order_lines.append({
                'id': line['id'],
                'product_name': product_name,
                'description': line.get('name'),
                'quantity': line.get('product_uom_qty'),
                'unit_price': line.get('price_unit'),
                'subtotal': line.get('price_subtotal')
            })
    
    partner_id = None
    partner_name = None
    if q.get('partner_id'):
        if isinstance(q['partner_id'], list):
            partner_id = q['partner_id'][0]
            partner_name = q['partner_id'][1]
        else:
            partner_id = q['partner_id']
    
    return {
        "quotation": QuotationResponse(
            id=q['id'],
            name=q.get('name', ''),
            partner_id=partner_id,
            partner_name=partner_name,
            amount_total=q.get('amount_total'),
            state=q.get('state'),
            date_order=q.get('date_order'),
            write_date=q.get('write_date')
        ),
        "details": {
            "amount_untaxed": q.get('amount_untaxed'),
            "amount_tax": q.get('amount_tax'),
            "order_lines": order_lines,
            "lines_count": len(order_lines)
        }
    }
