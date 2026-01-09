"""
Pydantic models for Tasks (project.task)
"""
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class TaskCreate(BaseModel):
    """Create a new To-Do task"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2048)
    priority: Optional[str] = Field("0", description="0=Normal, 1=Important, 2=Very Important")
    assigned_to: Optional[int] = Field(None, description="User ID to assign task to")


class TaskUpdate(BaseModel):
    """Update an existing To-Do task"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    priority: Optional[str] = None
    assigned_to: Optional[int] = None
    state: Optional[str] = Field(None, description="01_in_progress, 1_done, etc.")


class TaskResponse(BaseModel):
    """To-Do task response"""
    id: int
    name: str
    description: Optional[str] = None
    priority: str = "0"
    state: Optional[str] = None
    assigned_to: Optional[int] = None
    assigned_users: Optional[list] = None
    created_date: Optional[str] = None
    project_id: Optional[list] = None  # Can be False in Odoo, handled in endpoint
    is_closed: Optional[bool] = None
    is_todo: Optional[bool] = None
    
    model_config = ConfigDict(from_attributes=True)
