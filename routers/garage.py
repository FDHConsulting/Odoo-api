"""
Garage Router - Vehicles and Interventions management
Requires: garage_simple Odoo module
"""
import logging
import xmlrpc.client
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Header, Query

from core import (
    verify_api_key,
    ODOO_URL,
    ODOO_DB
)
from models.garage import (
    VehicleCreate,
    VehicleUpdate,
    VehicleResponse,
    InterventionCreate,
    InterventionUpdate,
    InterventionResponse
)

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# VEHICLE ENDPOINTS
# ============================================================================

@router.post("/vehicles/", response_model=VehicleResponse, tags=["Garage"])
async def create_vehicle(vehicle: VehicleCreate, authorization: str = Header(None)):
    """
    🚗 Créer un nouveau véhicule dans Odoo
    
    Modèle: garage.vehicle (Module garage_simple)
    """
    user_info = verify_api_key(authorization)
    
    try:
        # Connexion Odoo
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Préparer les données pour garage.vehicle (champs natifs)
        vehicle_data = {
            'name': vehicle.plate or vehicle.name,  # name = immatriculation dans garage.vehicle
        }
        
        # Mapper les champs garage.vehicle
        if vehicle.vin is not None:
            vehicle_data['vin'] = vehicle.vin
        if vehicle.brand is not None:
            vehicle_data['brand'] = vehicle.brand
        if vehicle.model is not None:
            vehicle_data['model'] = vehicle.model
        if vehicle.year is not None:
            vehicle_data['year'] = vehicle.year
        if vehicle.owner_id is not None:
            vehicle_data['client_id'] = vehicle.owner_id  # client_id dans garage.vehicle
        if vehicle.mileage is not None:
            vehicle_data['km_current'] = vehicle.mileage
        if vehicle.fuel_type is not None:
            vehicle_data['fuel_type'] = vehicle.fuel_type
        
        # Créer le véhicule
        vehicle_id = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'garage.vehicle', 'create',
            [vehicle_data]
        )
        
        logger.info(f"✅ Véhicule créé: ID={vehicle_id}, name={vehicle_data['name']}")
        
        # Récupérer le véhicule créé
        fields = ['id', 'name', 'vin', 'brand', 'model', 'year', 
                 'client_id', 'km_current', 'fuel_type', 'create_date', 'write_date']
        
        vehicle_record = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'garage.vehicle', 'read',
            [vehicle_id], {'fields': fields}
        )[0]
        
        # Formater la réponse
        owner_name = None
        owner_id = None
        if vehicle_record.get('client_id'):
            if isinstance(vehicle_record['client_id'], list):
                owner_id = vehicle_record['client_id'][0]
                owner_name = vehicle_record['client_id'][1]
            else:
                owner_id = vehicle_record['client_id']
        
        return VehicleResponse(
            id=vehicle_record['id'],
            name=vehicle_record['name'],
            brand=vehicle_record.get('brand'),
            model=vehicle_record.get('model'),
            year=vehicle_record.get('year'),
            vin=vehicle_record.get('vin'),
            plate=vehicle_record.get('name'),  # name = plate dans garage.vehicle
            owner_id=owner_id,
            owner_name=owner_name,
            color=None,  # Pas dans garage.vehicle
            fuel_type=vehicle_record.get('fuel_type'),
            mileage=vehicle_record.get('km_current'),
            notes=None,  # Pas dans garage.vehicle
            create_date=vehicle_record.get('create_date'),
            write_date=vehicle_record.get('write_date')
        )
    
    except Exception as e:
        logger.error(f"❌ Erreur création véhicule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/vehicles/", response_model=List[VehicleResponse], tags=["Garage"])
async def list_vehicles(
    authorization: str = Header(None),
    plate: Optional[str] = Query(None, description="Filtrer par immatriculation (ex: 1ABC321)"),
    owner_id: Optional[int] = Query(None, description="Filtrer par ID propriétaire (client)"),
    owner_name: Optional[str] = Query(None, description="Filtrer par nom propriétaire (ex: Vincent Duchateau)"),
    brand: Optional[str] = Query(None, description="Filtrer par marque (ex: Peugeot, Citroën)"),
    limit: int = Query(100, le=1000, description="Nombre maximum de résultats")
):
    """
    🚗 Lister tous les véhicules du garage
    
    Retourne la liste complète des véhicules enregistrés avec:
    - Informations d'identification (plaque, VIN, marque, modèle)
    - Caractéristiques (année, couleur, carburant, kilométrage)
    - Propriétaire (client)
    
    Exemples:
    - Tous les véhicules: GET /vehicles/
    - Par immatriculation: GET /vehicles/?plate=1ABC321
    - Par marque: GET /vehicles/?brand=Peugeot
    - Par client ID: GET /vehicles/?owner_id=12
    - Par nom client: GET /vehicles/?owner_name=Vincent%20Duchateau
    """
    user_info = verify_api_key(authorization)
    
    try:
        logger.info(f"🔍 list_vehicles called with: plate={plate}, owner_id={owner_id}, owner_name={owner_name}, brand={brand}")
        
        # Connexion Odoo
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Si recherche par nom de propriétaire, trouver l'owner_id d'abord
        if owner_name and not owner_id:
            partner_ids = models.execute_kw(
                ODOO_DB, uid, user_info["password"],
                'res.partner', 'search',
                [[('name', 'ilike', owner_name)]]
            )
            if partner_ids:
                owner_id = partner_ids[0]  # Prendre le premier résultat
            else:
                return []  # Aucun client trouvé
        
        # Construire le domaine de recherche
        domain = []
        if plate:
            domain.append(('name', 'ilike', plate))
        if owner_id:
            domain.append(('client_id', '=', owner_id))
        if brand:
            domain.append(('brand', 'ilike', brand))
        
        # Rechercher les véhicules
        vehicle_ids = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'garage.vehicle', 'search',
            [domain],
            {'limit': limit}
        )
        
        if not vehicle_ids:
            return []
        
        # Lire les données
        fields = ['id', 'name', 'vin', 'brand', 'model', 'year',
                 'client_id', 'km_current', 'fuel_type', 'create_date', 'write_date']
        
        vehicles = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'garage.vehicle', 'read',
            [vehicle_ids], {'fields': fields}
        )
        
        # Formater les réponses
        result = []
        for v in vehicles:
            owner_name = None
            owner_id_val = None
            if v.get('client_id'):
                if isinstance(v['client_id'], list):
                    owner_id_val = v['client_id'][0]
                    owner_name = v['client_id'][1]
                else:
                    owner_id_val = v['client_id']
            
            result.append(VehicleResponse(
                id=v['id'],
                name=v['name'],
                brand=v.get('brand'),
                model=v.get('model'),
                year=v.get('year'),
                vin=v.get('vin'),
                plate=v.get('name'),  # name = plate
                owner_id=owner_id_val,
                owner_name=owner_name,
                color=None,
                fuel_type=v.get('fuel_type'),
                mileage=v.get('km_current'),
                notes=None,
                create_date=v.get('create_date'),
                write_date=v.get('write_date')
            ))
        
        return result
    
    except Exception as e:
        logger.error(f"❌ Erreur listage véhicules: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/vehicles/{vehicle_id}", response_model=VehicleResponse, tags=["Garage"])
async def get_vehicle(vehicle_id: int, authorization: str = Header(None)):
    """
    🚗 Récupérer un véhicule par ID
    """
    user_info = verify_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        fields = ['id', 'name', 'vin', 'brand', 'model', 'year',
                 'client_id', 'km_current', 'fuel_type', 'create_date', 'write_date']
        
        vehicle = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'garage.vehicle', 'read',
            [[vehicle_id]], {'fields': fields}
        )
        
        if not vehicle:
            raise HTTPException(status_code=404, detail=f"Véhicule {vehicle_id} non trouvé")
        
        v = vehicle[0]
        owner_name = None
        owner_id_val = None
        if v.get('client_id'):
            if isinstance(v['client_id'], list):
                owner_id_val = v['client_id'][0]
                owner_name = v['client_id'][1]
            else:
                owner_id_val = v['client_id']
        
        return VehicleResponse(
            id=v['id'],
            name=v['name'],
            brand=v.get('brand'),
            model=v.get('model'),
            year=v.get('year'),
            vin=v.get('vin'),
            plate=v.get('name'),
            owner_id=owner_id_val,
            owner_name=owner_name,
            color=None,
            fuel_type=v.get('fuel_type'),
            mileage=v.get('km_current'),
            notes=None,
            create_date=v.get('create_date'),
            write_date=v.get('write_date')
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erreur récupération véhicule {vehicle_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/vehicles/{vehicle_id}", response_model=VehicleResponse, tags=["Garage"])
async def update_vehicle(vehicle_id: int, vehicle: VehicleUpdate, authorization: str = Header(None)):
    """
    🚗 Mettre à jour un véhicule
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
        field_mapping = {
            'plate': 'name',        # immatriculation
            'vin': 'vin',
            'brand': 'brand',
            'model': 'model',
            'year': 'year',
            'owner_id': 'client_id',    # Many2one res.partner
            'mileage': 'km_current',
            'fuel_type': 'fuel_type'
            # 'color' et 'notes' supprimés (n'existent pas dans garage.vehicle)
        }
        
        for field, value in vehicle.model_dump(exclude_unset=True).items():
            if value is not None and field in field_mapping:
                odoo_field = field_mapping[field]
                update_data[odoo_field] = value
        
        if not update_data:
            raise HTTPException(status_code=400, detail="Aucune donnée à mettre à jour")
        
        # Mettre à jour
        success = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'garage.vehicle', 'write',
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


@router.delete("/vehicles/{vehicle_id}", tags=["Garage"])
async def delete_vehicle(vehicle_id: int, authorization: str = Header(None)):
    """
    🚗 Supprimer un véhicule
    """
    user_info = verify_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        success = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'garage.vehicle', 'unlink',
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
# INTERVENTION ENDPOINTS
# ============================================================================

@router.get("/statuses", tags=["Garage"])
async def get_intervention_statuses(authorization: str = Header(None)):
    """
    📋 Obtenir la liste des statuts disponibles pour les interventions
    
    Retourne tous les stages (étapes) configurés dans Odoo pour les maintenance.request.
    Utile pour savoir quels statuts utiliser lors des filtres.
    """
    user_info = verify_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Récupérer tous les stages de maintenance.request
        stage_ids = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'maintenance.stage', 'search',
            [[]]
        )
        
        if not stage_ids:
            return {"stages": [], "message": "Aucun statut configuré"}
        
        stages = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'maintenance.stage', 'read',
            [stage_ids],
            {'fields': ['id', 'name', 'sequence', 'done']}
        )
        
        return {
            "stages": [
                {
                    "id": s['id'],
                    "name": s['name'],
                    "sequence": s['sequence'],
                    "is_done": s.get('done', False),
                    "description": "Intervention terminée" if s.get('done') else "Intervention en cours ou à venir"
                }
                for s in sorted(stages, key=lambda x: x['sequence'])
            ],
            "total": len(stages)
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur récupération statuts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/interventions/", response_model=List[InterventionResponse], tags=["Garage"])
async def list_interventions(
    authorization: str = Header(None),
    vehicle_id: Optional[int] = Query(None, description="Filtrer par ID véhicule (equipment_id)"),
    plate: Optional[str] = Query(None, description="Filtrer par immatriculation véhicule (ex: 1ABC321)"),
    owner_id: Optional[int] = Query(None, description="WHO: Filtrer par ID propriétaire (res.partner)"),
    owner_name: Optional[str] = Query(None, description="WHO: Filtrer par nom propriétaire (recherche partielle)"),
    status: Optional[str] = Query(None, description="Filtrer par statut: 'new' (Nouveau), 'in_progress' (En cours), 'done' (Terminé)"),
    technician_id: Optional[int] = Query(None, description="WHO: Filtrer par ID technicien (user_id)"),
    schedule_date_from: Optional[str] = Query(None, description="WHEN: Date planifiée à partir de (YYYY-MM-DD)"),
    schedule_date_to: Optional[str] = Query(None, description="WHEN: Date planifiée jusqu'à (YYYY-MM-DD)"),
    done_date_from: Optional[str] = Query(None, description="WHEN: Date réalisée à partir de (YYYY-MM-DD)"),
    done_date_to: Optional[str] = Query(None, description="WHEN: Date réalisée jusqu'à (YYYY-MM-DD)"),
    limit: int = Query(100, le=1000, description="Nombre maximum de résultats (max 1000)")
):
    """
    🔧 Lister toutes les interventions / maintenances
    
    🎯 Recherche WHO/WHEN/WHAT:
    - WHO: Chercher par propriétaire véhicule (owner_name), technicien (technician_id)
    - WHEN: Filtrer par dates planifiées ou dates réalisées (done_date)
    - WHAT: Filtrer par statut, plaque véhicule
    
    Statuts disponibles:
    - new: Nouvelle intervention (non démarrée)
    - in_progress: Intervention en cours
    - done: Intervention terminée
    
    Type de maintenance:
    - preventive: Maintenance préventive (révision, entretien régulier)
    - corrective: Maintenance corrective (réparation, panne)
    
    Exemples:
    - Toutes les interventions: GET /interventions/
    - En cours: GET /interventions/?status=in_progress
    - Pour véhicule 2: GET /interventions/?vehicle_id=2
    - Par technicien: GET /interventions/?technician_id=5
    - Cette semaine: GET /interventions/?schedule_date_from=2025-12-29&schedule_date_to=2026-01-05
    - Par immatriculation: GET /interventions/?plate=1ABC321
    """
    user_info = verify_api_key(authorization)
    
    try:
        common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
        uid = common.authenticate(ODOO_DB, user_info["user"], user_info["password"], {})
        
        if not uid:
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
        
        # Si recherche par plaque, trouver le véhicule d'abord
        if plate and not vehicle_id:
            vehicle_search = models.execute_kw(
                ODOO_DB, uid, user_info["password"],
                'garage.vehicle', 'search',
                [[('name', 'ilike', plate)]], {'limit': 1}
            )
            if vehicle_search:
                vehicle_id = vehicle_search[0]
        
        # WHO: Si recherche par owner (propriétaire véhicule)
        if (owner_id or owner_name) and not vehicle_id:
            # Trouver les véhicules du propriétaire
            owner_domain = []
            if owner_id:
                owner_domain.append(('client_id', '=', owner_id))
            elif owner_name:
                # Rechercher le partner d'abord
                partner_ids = models.execute_kw(
                    ODOO_DB, uid, user_info["password"],
                    'res.partner', 'search',
                    [[('name', 'ilike', owner_name)]]
                )
                if partner_ids:
                    owner_domain.append(('client_id', 'in', partner_ids))
                else:
                    return []  # Aucun propriétaire trouvé
            
            # Récupérer les véhicules de ce propriétaire
            vehicle_ids_list = models.execute_kw(
                ODOO_DB, uid, user_info["password"],
                'garage.vehicle', 'search',
                [owner_domain]
            )
            
            if not vehicle_ids_list:
                return []  # Aucun véhicule trouvé pour ce propriétaire
        
        # Construire le domaine de recherche WHO/WHEN/WHAT
        domain = []
        
        # WHAT: Véhicule
        if vehicle_id:
            domain.append(('vehicle_id', '=', vehicle_id))
        elif (owner_id or owner_name) and vehicle_ids_list:
            # Filtrer par tous les véhicules du propriétaire
            domain.append(('vehicle_id', 'in', vehicle_ids_list))
        
        # WHEN: Date planifiée
        if schedule_date_from:
            domain.append(('date_in', '>=', schedule_date_from))
        if schedule_date_to:
            domain.append(('date_in', '<=', schedule_date_to))
        
        # WHEN: Date réalisée (terminée)
        if done_date_from:
            domain.append(('date_done', '>=', done_date_from))
        if done_date_to:
            domain.append(('date_done', '<=', done_date_to))
        
        # WHO: Technicien
        if technician_id:
            domain.append(('user_id', '=', technician_id))
        
        # Rechercher interventions
        intervention_ids = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'garage.repair', 'search',
            [domain],
            {'limit': limit, 'order': 'date_in desc'}
        )
        
        if not intervention_ids:
            return []
        
        # Lire les données
        fields = ['id', 'name', 'vehicle_id', 'notes', 'priority',
                 'date_in', 'date_planned', 'date_done', 'user_id', 'state',
                 'create_date', 'write_date', 'total_price']
        
        interventions = models.execute_kw(
            ODOO_DB, uid, user_info["password"],
            'garage.repair', 'read',
            [intervention_ids], {'fields': fields}
        )
        
        result = []
        for i in interventions:
            # WHAT: Véhicule
            vehicle_id_val = None
            vehicle_name = None
            if i.get('vehicle_id'):
                if isinstance(i['vehicle_id'], list):
                    vehicle_id_val = i['vehicle_id'][0]
                    vehicle_name = i['vehicle_id'][1]
                else:
                    vehicle_id_val = i['vehicle_id']
            
            # Récupérer infos véhicule (plaque + propriétaire)
            vehicle_plate = None
            owner_id_val = None
            owner_name = None
            if vehicle_id_val:
                vehicle_data = models.execute_kw(
                    ODOO_DB, uid, user_info["password"],
                    'garage.vehicle', 'read',
                    [[vehicle_id_val]],
                    {'fields': ['name', 'client_id']}
                )
                if vehicle_data:
                    v = vehicle_data[0]
                    vehicle_plate = v.get('name')  # name = plate
                    
                    # WHO: Propriétaire (client_id)
                    if v.get('client_id'):
                        if isinstance(v['client_id'], list):
                            owner_id_val = v['client_id'][0]
                            owner_name = v['client_id'][1]
                        else:
                            owner_id_val = v['client_id']
            
            # WHO: Technicien
            technician_id_val = None
            technician_name = None
            if i.get('user_id'):
                if isinstance(i['user_id'], list):
                    technician_id_val = i['user_id'][0]
                    technician_name = i['user_id'][1]
                else:
                    technician_id_val = i['user_id']
            
            result.append(InterventionResponse(
                id=i['id'],
                name=i.get('name', ''),
                # WHAT: Véhicule
                vehicle_id=vehicle_id_val,
                vehicle_name=vehicle_name,
                vehicle_plate=vehicle_plate,
                # WHO: Propriétaire
                owner_id=owner_id_val,
                owner_name=owner_name,
                # WHO: Technicien
                technician_id=technician_id_val,
                technician_name=technician_name,
                # WHEN: Dates
                date_in=i.get('date_in'),
                date_planned=i.get('date_planned'),
                date_done=i.get('date_done'),
                # WHAT: Détails
                state=i.get('state'),
                priority=i.get('priority'),
                notes=i.get('notes'),
                total_price=i.get('total_price'),
                # Meta
                create_date=i.get('create_date'),
                write_date=i.get('write_date')
            ))
        
        return result
    
    except Exception as e:
        logger.error(f"❌ Erreur listage interventions: {e}")
        raise HTTPException(status_code=500, detail=str(e))
