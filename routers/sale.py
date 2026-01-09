"""
Sale Orders (Devis) Router
Provides endpoints for managing Odoo sale orders
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, Dict, Any, List
import logging

from core import (
    verify_api_key, 
    get_odoo_connection,
    odoo_str,
    odoo_list,
    odoo_bool,
    ODOO_DB
)
from models.sale import SaleOrderCreate, SaleOrderUpdate, SaleOrderLineCreate

router = APIRouter(prefix="/sale", tags=["Sale Orders"])
logger = logging.getLogger(__name__)


@router.get("/orders/")
def list_sale_orders(
    partner_id: Optional[int] = Query(None, description="WHO: Filter by partner ID"),
    partner_name: Optional[str] = Query(None, description="WHO: Filter by partner name (partial match)"),
    state: Optional[str] = Query(None, description="Filter by state: draft, sent, sale, done, cancel"),
    user_id: Optional[int] = Query(None, description="WHO: Filter by salesperson ID"),
    salesperson_name: Optional[str] = Query(None, description="WHO: Filter by salesperson name (partial match)"),
    date_from: Optional[str] = Query(None, description="WHEN: Filter from date (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="WHEN: Filter to date (YYYY-MM-DD)"),
    amount_min: Optional[float] = Query(None, description="WHAT: Filter by minimum amount (€)"),
    amount_max: Optional[float] = Query(None, description="WHAT: Filter by maximum amount (€)"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    api_key: str = Depends(verify_api_key)
):
    """
    List sale orders with optional filters
    
    🎯 Recherche WHO/WHEN/WHAT:
    - WHO: Chercher par client (partner_name), vendeur (salesperson_name)
    - WHEN: Filtrer par période (date_from/to)
    - WHAT: Filtrer par montant (amount_min/max), état
    
    States:
    - draft: Devis brouillon
    - sent: Devis envoyé
    - sale: Bon de commande
    - done: Verrouillé
    - cancel: Annulé
    """
    try:
        models, uid, api_key = get_odoo_connection(api_key)
        
        # Build search domain
        domain = []
        
        if partner_id:
            domain.append(('partner_id', '=', partner_id))
        
        if partner_name:
            # Search partner first
            partner_ids = models.execute_kw(
                ODOO_DB, uid, api_key,
                'res.partner', 'search',
                [[('name', 'ilike', partner_name)]]
            )
            if partner_ids:
                domain.append(('partner_id', 'in', partner_ids))
            else:
                return []
        
        if state:
            domain.append(('state', '=', state))
        
        if user_id:
            domain.append(('user_id', '=', user_id))
        
        # WHO: Salesperson by name
        if salesperson_name:
            user_ids = models.execute_kw(
                ODOO_DB, uid, api_key,
                'res.users', 'search',
                [[('name', 'ilike', salesperson_name)]]
            )
            if user_ids:
                domain.append(('user_id', 'in', user_ids))
            else:
                return []
        
        # WHEN: Date range
        if date_from:
            domain.append(('date_order', '>=', date_from))
        
        if date_to:
            domain.append(('date_order', '<=', date_to))
        
        # WHAT: Amount range
        if amount_min:
            domain.append(('amount_total', '>=', amount_min))
        
        if amount_max:
            domain.append(('amount_total', '<=', amount_max))
        
        # Search sale orders
        order_ids = models.execute_kw(
            ODOO_DB, uid, api_key,
            'sale.order', 'search',
            [domain],
            {'limit': limit, 'offset': offset, 'order': 'date_order desc'}
        )
        
        if not order_ids:
            return []
        
        # Read sale order details
        orders = models.execute_kw(
            ODOO_DB, uid, api_key,
            'sale.order', 'read',
            [order_ids],
            {'fields': [
                'name', 'partner_id', 'date_order', 'validity_date',
                'amount_untaxed', 'amount_tax', 'amount_total',
                'state', 'user_id', 'team_id', 'note',
                'payment_term_id', 'pricelist_id', 'currency_id',
                'order_line', 'invoice_status', 'delivery_status'
            ]}
        )
        
        # Format response: WHO/WHEN/WHAT fields properly
        result = []
        for order in orders:
            # WHO: Partner (client)
            partner_id_val = None
            partner_name = None
            if order.get('partner_id'):
                if isinstance(order['partner_id'], list):
                    partner_id_val = order['partner_id'][0]
                    partner_name = order['partner_id'][1]
                else:
                    partner_id_val = order['partner_id']
            
            # WHO: Salesperson
            user_id_val = None
            salesperson_name = None
            if order.get('user_id'):
                if isinstance(order['user_id'], list):
                    user_id_val = order['user_id'][0]
                    salesperson_name = order['user_id'][1]
                else:
                    user_id_val = order['user_id']
            
            # Format order with WHO info
            formatted = {
                'id': order['id'],
                'name': order['name'],
                # WHO
                'partner_id': partner_id_val,
                'partner_name': partner_name,
                'user_id': user_id_val,
                'salesperson_name': salesperson_name,
                # WHEN
                'date_order': order.get('date_order'),
                'validity_date': order.get('validity_date'),
                # WHAT
                'amount_untaxed': order.get('amount_untaxed'),
                'amount_tax': order.get('amount_tax'),
                'amount_total': order.get('amount_total'),
                'state': order.get('state'),
                # Other fields
                'team_id': order.get('team_id'),
                'note': order.get('note'),
                'order_line': order.get('order_line'),
                'invoice_status': order.get('invoice_status'),
                'delivery_status': order.get('delivery_status')
            }
            result.append(formatted)
        
        return result
        
    except Exception as e:
        logger.error(f"Error listing sale orders: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/orders/{order_id}")
def get_sale_order(
    order_id: int,
    include_lines: bool = Query(True, description="Include order lines details"),
    api_key: str = Depends(verify_api_key)
):
    """Get detailed information about a specific sale order"""
    try:
        models, uid, api_key = get_odoo_connection(api_key)
        
        # Read sale order
        orders = models.execute_kw(
            ODOO_DB, uid, api_key,
            'sale.order', 'read',
            [[order_id]],
            {'fields': [
                'name', 'partner_id', 'partner_invoice_id', 'partner_shipping_id',
                'date_order', 'validity_date', 'create_date', 'write_date',
                'amount_untaxed', 'amount_tax', 'amount_total',
                'state', 'user_id', 'team_id', 'note',
                'payment_term_id', 'pricelist_id', 'currency_id',
                'order_line', 'invoice_status', 'delivery_status',
                'fiscal_position_id', 'company_id'
            ]}
        )
        
        if not orders:
            raise HTTPException(status_code=404, detail=f"Sale order {order_id} not found")
        
        order = orders[0]
        
        # Get order lines if requested
        if include_lines and order.get('order_line'):
            line_ids = order['order_line']
            lines = models.execute_kw(
                ODOO_DB, uid, api_key,
                'sale.order.line', 'read',
                [line_ids],
                {'fields': [
                    'name', 'product_id', 'product_uom_qty', 'product_uom',
                    'price_unit', 'price_subtotal', 'price_total', 'price_tax',
                    'discount', 'tax_id', 'state'
                ]}
            )
            order['order_line_details'] = lines
        
        return order
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting sale order {order_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/orders/")
def create_sale_order(
    order: SaleOrderCreate,
    api_key: str = Depends(verify_api_key)
):
    """Create a new sale order (devis)"""
    try:
        models, uid, api_key = get_odoo_connection(api_key)
        
        # Prepare values
        values = {
            'partner_id': order.partner_id,
        }
        
        if order.date_order:
            values['date_order'] = order.date_order
        if order.validity_date:
            values['validity_date'] = order.validity_date
        if order.note:
            values['note'] = order.note
        if order.payment_term_id:
            values['payment_term_id'] = order.payment_term_id
        if order.user_id:
            values['user_id'] = order.user_id
        
        # Create sale order
        order_id = models.execute_kw(
            ODOO_DB, uid, api_key,
            'sale.order', 'create',
            [values]
        )
        
        logger.info(f"Created sale order {order_id}")
        
        # Return created order
        return get_sale_order(order_id, include_lines=True, api_key=api_key)
        
    except Exception as e:
        logger.error(f"Error creating sale order: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/orders/{order_id}")
def update_sale_order(
    order_id: int,
    order: SaleOrderUpdate,
    api_key: str = Depends(verify_api_key)
):
    """Update an existing sale order"""
    try:
        models, uid, api_key = get_odoo_connection(api_key)
        
        # Check if order exists
        exists = models.execute_kw(
            ODOO_DB, uid, api_key,
            'sale.order', 'search',
            [[[('id', '=', order_id)]]]
        )
        
        if not exists:
            raise HTTPException(status_code=404, detail=f"Sale order {order_id} not found")
        
        # Prepare update values
        values = {}
        
        if order.partner_id is not None:
            values['partner_id'] = order.partner_id
        if order.date_order is not None:
            values['date_order'] = order.date_order
        if order.validity_date is not None:
            values['validity_date'] = order.validity_date
        if order.note is not None:
            values['note'] = order.note
        if order.state is not None:
            values['state'] = order.state
        if order.payment_term_id is not None:
            values['payment_term_id'] = order.payment_term_id
        if order.user_id is not None:
            values['user_id'] = order.user_id
        
        if not values:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        # Update sale order
        models.execute_kw(
            ODOO_DB, uid, api_key,
            'sale.order', 'write',
            [[order_id], values]
        )
        
        logger.info(f"Updated sale order {order_id}")
        
        # Return updated order
        return get_sale_order(order_id, include_lines=True, api_key=api_key)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating sale order {order_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/orders/{order_id}/lines/")
def add_order_line(
    order_id: int,
    line: SaleOrderLineCreate,
    api_key: str = Depends(verify_api_key)
):
    """Add a line to a sale order"""
    try:
        models, uid, api_key = get_odoo_connection(api_key)
        
        # Check if order exists
        exists = models.execute_kw(
            ODOO_DB, uid, api_key,
            'sale.order', 'search',
            [[[('id', '=', order_id)]]]
        )
        
        if not exists:
            raise HTTPException(status_code=404, detail=f"Sale order {order_id} not found")
        
        # Prepare line values
        values = {
            'order_id': order_id,
            'product_id': line.product_id,
            'product_uom_qty': line.product_uom_qty,
        }
        
        if line.price_unit is not None:
            values['price_unit'] = line.price_unit
        if line.discount is not None:
            values['discount'] = line.discount
        if line.name is not None:
            values['name'] = line.name
        
        # Create order line
        line_id = models.execute_kw(
            ODOO_DB, uid, api_key,
            'sale.order.line', 'create',
            [values]
        )
        
        logger.info(f"Added line {line_id} to sale order {order_id}")
        
        # Return updated order
        return get_sale_order(order_id, include_lines=True, api_key=api_key)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding line to sale order {order_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/orders/{order_id}/confirm")
def confirm_sale_order(
    order_id: int,
    api_key: str = Depends(verify_api_key)
):
    """Confirm a sale order (convert from quotation to sales order)"""
    try:
        models, uid, api_key = get_odoo_connection(api_key)
        
        # Call action_confirm method
        result = models.execute_kw(
            ODOO_DB, uid, api_key,
            'sale.order', 'action_confirm',
            [[order_id]]
        )
        
        logger.info(f"Confirmed sale order {order_id}")
        
        # Return updated order
        return get_sale_order(order_id, include_lines=True, api_key=api_key)
        
    except Exception as e:
        logger.error(f"Error confirming sale order {order_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/orders/{order_id}/cancel")
def cancel_sale_order(
    order_id: int,
    api_key: str = Depends(verify_api_key)
):
    """Cancel a sale order"""
    try:
        models, uid, api_key = get_odoo_connection(api_key)
        
        # Call action_cancel method
        result = models.execute_kw(
            ODOO_DB, uid, api_key,
            'sale.order', 'action_cancel',
            [[order_id]]
        )
        
        logger.info(f"Cancelled sale order {order_id}")
        
        # Return updated order
        return get_sale_order(order_id, include_lines=True, api_key=api_key)
        
    except Exception as e:
        logger.error(f"Error cancelling sale order {order_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
