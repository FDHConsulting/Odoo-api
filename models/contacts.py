"""
Pydantic models for Contacts (res.partner)
"""
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class ContactCreate(BaseModel):
    """Create a new Contact"""
    name: str = Field(..., min_length=1, max_length=255)
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    mobile: Optional[str] = Field(None, description="Mobile number")
    street: Optional[str] = Field(None, description="Street address")
    city: Optional[str] = Field(None, description="City")
    zip: Optional[str] = Field(None, description="Postal code")
    country_id: Optional[int] = Field(None, description="Country ID")
    is_company: bool = Field(False, description="True if company, False if individual")
    company_type: Optional[str] = Field("person", description="'person' or 'company'")
    comment: Optional[str] = Field(None, description="Internal notes")


class ContactResponse(BaseModel):
    """Contact response"""
    id: int
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    street: Optional[str] = None
    city: Optional[str] = None
    zip: Optional[str] = None
    country_id: Optional[list] = None
    is_company: bool = False
    create_date: Optional[str] = None
    
    @field_validator('email', 'phone', 'mobile', 'street', 'city', 'zip', 'create_date', mode='before')
    @classmethod
    def convert_false_to_none(cls, v):
        """Convert False to None for Odoo compatibility"""
        return None if v is False else v
