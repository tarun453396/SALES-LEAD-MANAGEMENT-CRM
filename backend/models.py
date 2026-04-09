from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    full_name = Column(String)
    role = Column(String, default="Sales Rep") # Admin, Manager, Sales Rep
    is_active = Column(Integer, default=1)
    
    activities = relationship("ActivityLog", back_populates="user")

class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    company = Column(String)
    email = Column(String, unique=True, index=True)
    phone = Column(String)
    source = Column(String) # Organic, Paid, Referral
    industry = Column(String)
    status = Column(String, default="New") # New, Contacted, Qualified, Proposal, Negotiation, Won, Lost
    lead_score = Column(Float, default=0.0)
    win_loss_reason = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    interactions = relationship("Interaction", back_populates="lead")
    stage_histories = relationship("LeadStageHistory", back_populates="lead")

class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"))
    type = Column(String) # Email, Call, Meeting, Note
    notes = Column(Text)
    document_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    lead = relationship("Lead", back_populates="interactions")

class LeadStageHistory(Base):
    __tablename__ = "lead_stage_histories"
    
    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"))
    status = Column(String)
    entered_at = Column(DateTime, default=datetime.utcnow)
    
    lead = relationship("Lead", back_populates="stage_histories")

class ActivityLog(Base):
    __tablename__ = "activity_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    action = Column(String) # Created Lead, Changed Status, Scheduled Meeting
    description = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="activities")
