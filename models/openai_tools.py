"""
Pydantic models for OpenAI Tool Calling
"""
from typing import Optional, Dict, Any
from pydantic import BaseModel


class ToolFunction(BaseModel):
    """OpenAI Tool Function definition"""
    name: str
    arguments: Dict[str, Any]


class ToolCallRequest(BaseModel):
    """OpenAI Tool Call request"""
    function: ToolFunction


class QuotationResponse(BaseModel):
    """Sale Order (Quotation) response"""
    id: int
    name: str
    partner_id: Optional[int] = None
    partner_name: Optional[str] = None
    amount_total: Optional[float] = None
    state: Optional[str] = None
    date_order: Optional[str] = None
    write_date: Optional[str] = None


class PartnerResponse(BaseModel):
    """Partner (Contact/Client) response"""
    id: int
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    is_company: Optional[bool] = None
    city: Optional[str] = None
    country_name: Optional[str] = None
