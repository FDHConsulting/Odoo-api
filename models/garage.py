"""
Pydantic models for Garage module (garage.vehicle + maintenance.request)
"""
from typing import Optional
from pydantic import BaseModel, Field, field_validator


# ============================================================================
# Vehicle Models
# ============================================================================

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


# ============================================================================
# Intervention Models
# ============================================================================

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
    # WHAT: Véhicule
    vehicle_id: Optional[int] = None
    vehicle_name: Optional[str] = None
    vehicle_plate: Optional[str] = None
    # WHO: Propriétaire véhicule
    owner_id: Optional[int] = None
    owner_name: Optional[str] = None
    # WHO: Technicien
    technician_id: Optional[int] = None
    technician_name: Optional[str] = None
    # WHEN: Dates
    date_in: Optional[str] = None  # Date entrée garage
    date_planned: Optional[str] = None  # Date planifiée
    date_done: Optional[str] = None  # Date réalisée
    # WHAT: Détails intervention
    state: Optional[str] = None  # État (draft, in_progress, done, cancel)
    priority: Optional[str] = None  # Priorité (0-3)
    notes: Optional[str] = None
    total_price: Optional[float] = None
    # Meta
    create_date: Optional[str] = None
    write_date: Optional[str] = None

    @field_validator('vehicle_name', 'vehicle_plate', 'owner_name', 'date_in',
                    'date_planned', 'date_done', 'technician_name', 'state', 'priority',
                    'notes', 'create_date', 'write_date', mode='before')
    @classmethod
    def convert_false_to_none(cls, v):
        """Convert False to None for Odoo compatibility"""
        return None if v is False else v
