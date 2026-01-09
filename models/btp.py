"""
Pydantic models for BTP (btp.chantier)
"""
from typing import Optional
from pydantic import BaseModel, Field


class ChantierResponse(BaseModel):
    """BTP Chantier response"""
    id: int
    name: str
    partner_id: Optional[int] = None
    partner_name: Optional[str] = None
    chantier_type: Optional[str] = None
    state: Optional[str] = None
    total_price: Optional[float] = None
    date_planned: Optional[str] = None
    write_date: Optional[str] = None


class ChantierUpdate(BaseModel):
    """Update BTP Chantier"""
    date_planned: Optional[str] = Field(None, description="New planned date (YYYY-MM-DD)")
    state: Optional[str] = Field(None, description="New state")
    chantier_type: Optional[str] = Field(None, description="New type")
