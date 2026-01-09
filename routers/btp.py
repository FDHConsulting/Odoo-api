"""
BTP Router - Chantiers management
Requires: btp_chantiers Odoo module
"""
import logging
import xmlrpc.client
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Header, Query

from core import verify_api_key, ODOO_URL, ODOO_DB
from models.btp import ChantierResponse, ChantierUpdate

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# BTP CHANTIERS ENDPOINTS
# ============================================================================

@router.get("/chantiers/", response_model=List[ChantierResponse], tags=["BTP"])
async def list_chantiers(
    authorization: str = Header(None),
    state: Optional[str] = Query(None, description="Filtrer par état (draft, in_progress, done, cancelled)"),
    partner_id: Optional[int] = Query(None, description="WHO: Filtrer par ID client"),
    partner_name: Optional[str] = Query(None, description="WHO: Filtrer par nom client (recherche partielle)"),
    chef_chantier_id: Optional[int] = Query(None, description="WHO: Filtrer par chef de chantier (res.users)"),
    chantier_type: Optional[str] = Query(None, description="WHAT: Filtrer par type (vmc, toiture, chauffage, etc.)"),
    chantier_name: Optional[str] = Query(None, description="WHAT: Recherche par nom de chantier (partielle)"),
    date_planned_from: Optional[str] = Query(None, description="WHEN: Date planifiée à partir de (YYYY-MM-DD)"),
    date_planned_to: Optional[str] = Query(None, description="WHEN: Date planifiée jusqu'à (YYYY-MM-DD)"),
    date_completion: Optional[str] = Query(None, description="WHEN: Date de réalisation (YYYY-MM-DD)"),
    limit: int = Query(50, le=500, description="Nombre maximum de résultats")
):
    """
    🏗️ Lister tous les chantiers BTP
    
    🎯 Recherche WHO/WHEN/WHAT:
    - WHO: Chercher par client (partner_name), chef de chantier (chef_chantier_id)
    - WHEN: Filtrer par dates planifiées (from/to) ou date de réalisation
    - WHAT: Filtrer par type de chantier, nom de chantier
    
    États possibles:
    - draft: Brouillon
    - in_progress: En cours
    - done: Terminé
    - cancelled: Annulé
    """
    user_info = verify_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Construire le domaine de recherche WHO/WHEN/WHAT
        domain = []
        
        # WHAT: Type et nom de chantier
        if chantier_type:
            domain.append(('chantier_type', '=', chantier_type))
        
        if chantier_name:
            domain.append(('name', 'ilike', chantier_name))
        
        if state:
            domain.append(('state', '=', state))
        
        # WHO: Client (partner)
        if partner_id:
            domain.append(('partner_id', '=', partner_id))
        
        if partner_name:
            # Recherche par nom de client (sub-query)
            partner_ids = models.execute_kw(
                ODOO_DB, uid, user_info["password"],
                'res.partner', 'search',
                [[('name', 'ilike', partner_name)]]
            )
            if partner_ids:
                domain.append(('partner_id', 'in', partner_ids))
            else:
                return []  # Aucun client trouvé
        
        # WHO: Chef de chantier
        if chef_chantier_id:
            domain.append(('chef_chantier_id', '=', chef_chantier_id))
        
        # WHEN: Dates planifiées
        if date_planned_from:
            domain.append(('date_planned', '>=', date_planned_from))
        
        if date_planned_to:
            domain.append(('date_planned', '<=', date_planned_to))
        
        # WHEN: Date de réalisation (si le champ existe)
        if date_completion:
            domain.append(('date_completion', '=', date_completion))
        
        # Rechercher les chantiers
        chantier_ids = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'btp.chantier', 'search',
            [domain],
            {'limit': limit, 'order': 'date_planned desc'}
        )
        
        if not chantier_ids:
            return []
        
        # Lire les données
        fields = ['id', 'name', 'partner_id', 'chantier_type', 'state', 
                 'total_price', 'date_planned', 'write_date']
        
        chantiers = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'btp.chantier', 'read',
            [chantier_ids], {'fields': fields}
        )
        
        result = []
        for c in chantiers:
            partner_id_val = None
            partner_name = None
            if c.get('partner_id'):
                if isinstance(c['partner_id'], list):
                    partner_id_val = c['partner_id'][0]
                    partner_name = c['partner_id'][1]
                else:
                    partner_id_val = c['partner_id']
            
            result.append(ChantierResponse(
                id=c['id'],
                name=c.get('name', ''),
                partner_id=partner_id_val,
                partner_name=partner_name,
                chantier_type=c.get('chantier_type'),
                state=c.get('state'),
                total_price=c.get('total_price'),
                date_planned=c.get('date_planned'),
                write_date=c.get('write_date')
            ))
        
        return result
    
    except Exception as e:
        logger.error(f"❌ Erreur listage chantiers: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/chantiers/{chantier_id}", response_model=ChantierResponse, tags=["BTP"])
async def update_chantier(
    chantier_id: int,
    chantier: ChantierUpdate,
    authorization: str = Header(None)
):
    """
    🏗️ Mettre à jour un chantier BTP
    """
    user_info = verify_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Préparer les données de mise à jour
        update_data = {}
        for field, value in chantier.model_dump(exclude_unset=True).items():
            if value is not None:
                update_data[field] = value
        
        if not update_data:
            raise HTTPException(status_code=400, detail="Aucune donnée à mettre à jour")
        
        # Mettre à jour
        success = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'btp.chantier', 'write',
            [[chantier_id], update_data]
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Échec mise à jour chantier")
        
        logger.info(f"✅ Chantier mis à jour: ID={chantier_id}")
        
        # Récupérer le chantier mis à jour
        fields = ['id', 'name', 'partner_id', 'chantier_type', 'state',
                 'total_price', 'date_planned', 'write_date']
        
        chantier_record = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'btp.chantier', 'read',
            [[chantier_id]], {'fields': fields}
        )
        
        if not chantier_record:
            raise HTTPException(status_code=404, detail=f"Chantier {chantier_id} non trouvé")
        
        c = chantier_record[0]
        partner_id_val = None
        partner_name = None
        if c.get('partner_id'):
            if isinstance(c['partner_id'], list):
                partner_id_val = c['partner_id'][0]
                partner_name = c['partner_id'][1]
            else:
                partner_id_val = c['partner_id']
        
        return ChantierResponse(
            id=c['id'],
            name=c.get('name', ''),
            partner_id=partner_id_val,
            partner_name=partner_name,
            chantier_type=c.get('chantier_type'),
            state=c.get('state'),
            total_price=c.get('total_price'),
            date_planned=c.get('date_planned'),
            write_date=c.get('write_date')
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur mise à jour chantier {chantier_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
