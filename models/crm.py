"""
Pydantic models for CRM (crm.lead)
"""
from typing import Optional
from pydantic import BaseModel, Field, field_validator, ConfigDict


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
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    name: str
    contact_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None  # Odoo sometimes returns False instead of None
    stage_id: Optional[int] = None  # Odoo returns stage ID as int, not list
    expected_revenue: Optional[float] = None
    probability: Optional[float] = None
    description: Optional[str] = None
    create_date: Optional[str] = None
    
    @field_validator('phone', mode='before')
    @classmethod
    def coerce_phone(cls, v):
        """Convert False/0 to None"""
        if not v or v is False:
            return None
        return str(v)
    
    @field_validator('stage_id', mode='before')
    @classmethod
    def coerce_stage_id(cls, v):
        """Extract stage ID from [id, name] tuple or return int"""
        if isinstance(v, (list, tuple)) and len(v) > 0:
            return v[0]  # Return just the ID
        return v
