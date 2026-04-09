from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

class InteractionBase(BaseModel):
    type: str # Email, Call, Meeting, Note
    notes: Optional[str] = None
    document_url: Optional[str] = None

class InteractionCreate(InteractionBase):
    pass

class Interaction(InteractionBase):
    id: int
    lead_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class LeadStageHistory(BaseModel):
    id: int
    status: str
    entered_at: datetime
    
    class Config:
        from_attributes = True

class LeadBase(BaseModel):
    name: str
    company: str
    email: EmailStr
    phone: Optional[str] = None
    source: Optional[str] = "Organic"
    industry: Optional[str] = None
    status: Optional[str] = "New"
    win_loss_reason: Optional[str] = None

class LeadCreate(LeadBase):
    pass

class LeadUpdate(BaseModel):
    name: Optional[str] = None
    company: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    source: Optional[str] = None
    industry: Optional[str] = None
    status: Optional[str] = None
    lead_score: Optional[float] = None
    win_loss_reason: Optional[str] = None

class Lead(LeadBase):
    id: int
    lead_score: float
    created_at: datetime
    interactions: List[Interaction] = []
    stage_histories: List[LeadStageHistory] = []

    class Config:
        from_attributes = True

class ActivityLog(BaseModel):
    id: int
    action: str
    description: str
    created_at: datetime
    user_id: int

    class Config:
        from_attributes = True

class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: str

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    is_active: int

    class Config:
        from_attributes = True
