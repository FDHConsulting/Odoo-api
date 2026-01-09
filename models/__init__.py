"""
Pydantic models
"""
from .tasks import TaskCreate, TaskUpdate, TaskResponse
from .garage import (
    VehicleCreate, VehicleUpdate, VehicleResponse,
    InterventionCreate, InterventionUpdate, InterventionResponse
)
from .crm import LeadCreate, LeadResponse
from .contacts import ContactCreate, ContactResponse
from .sale import SaleOrderCreate, SaleOrderUpdate, SaleOrderLineCreate
from .users import UserResponse
from .btp import ChantierResponse, ChantierUpdate
from .openai_tools import ToolFunction, ToolCallRequest, QuotationResponse, PartnerResponse

__all__ = [
    'TaskCreate', 'TaskUpdate', 'TaskResponse',
    'VehicleCreate', 'VehicleUpdate', 'VehicleResponse',
    'InterventionCreate', 'InterventionUpdate', 'InterventionResponse',
    'LeadCreate', 'LeadResponse',
    'ContactCreate', 'ContactResponse',
    'UserResponse',
    'ChantierResponse', 'ChantierUpdate',
    'ToolFunction', 'ToolCallRequest', 'QuotationResponse', 'PartnerResponse'
]
