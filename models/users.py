"""
Pydantic models for Users (res.users)
"""
from typing import Optional
from pydantic import BaseModel, field_validator


class UserResponse(BaseModel):
    """User response"""
    id: int
    name: str
    login: str
    email: Optional[str] = None
    active: bool = True
    partner_id: Optional[list] = None
    
    @field_validator('email', mode='before')
    @classmethod
    def convert_false_to_none(cls, v):
        """Convert False to None for Odoo compatibility"""
        return None if v is False else v
