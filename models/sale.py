"""
Pydantic models for Sale Orders (Devis)
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class SaleOrderCreate(BaseModel):
    """Model for creating a sale order"""
    partner_id: int = Field(..., description="ID du client (res.partner)")
    date_order: Optional[str] = Field(None, description="Date du devis (YYYY-MM-DD)")
    validity_date: Optional[str] = Field(None, description="Date de validité")
    note: Optional[str] = Field(None, description="Notes")
    payment_term_id: Optional[int] = Field(None, description="Conditions de paiement")
    user_id: Optional[int] = Field(None, description="ID du commercial")


class SaleOrderUpdate(BaseModel):
    """Model for updating a sale order"""
    partner_id: Optional[int] = Field(None, description="ID du client")
    date_order: Optional[str] = Field(None, description="Date du devis")
    validity_date: Optional[str] = Field(None, description="Date de validité")
    note: Optional[str] = Field(None, description="Notes")
    state: Optional[str] = Field(None, description="État: draft, sent, sale, done, cancel")
    payment_term_id: Optional[int] = Field(None, description="Conditions de paiement")
    user_id: Optional[int] = Field(None, description="ID du commercial")


class SaleOrderLineCreate(BaseModel):
    """Model for creating a sale order line"""
    product_id: int = Field(..., description="ID du produit")
    product_uom_qty: float = Field(1.0, description="Quantité")
    price_unit: Optional[float] = Field(None, description="Prix unitaire")
    discount: Optional[float] = Field(0.0, description="Remise (%)")
    name: Optional[str] = Field(None, description="Description")
