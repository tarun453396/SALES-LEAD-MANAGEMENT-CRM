from sqlalchemy.orm import Session
import models, schemas
from passlib.context import CryptContext
from datetime import datetime

pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")

def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()

def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = get_password_hash(user.password)
    db_user = models.User(email=user.email, full_name=user.full_name, role=user.role, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def log_activity(db: Session, user_id: int, action: str, description: str):
    log = models.ActivityLog(user_id=user_id, action=action, description=description)
    db.add(log)
    db.commit()

def calculate_lead_score(lead: schemas.LeadCreate):
    score = 0.0
    if lead.source == "Referral":
        score += 20
    elif lead.source == "Organic":
        score += 10
    
    if lead.industry in ["Technology", "Finance"]:
        score += 15
        
    return score

def create_lead(db: Session, lead: schemas.LeadCreate, user_id: int):
    score = calculate_lead_score(lead)
    db_lead = models.Lead(**lead.dict(), lead_score=score)
    db.add(db_lead)
    db.commit()
    db.refresh(db_lead)
    
    # Log stage history
    history = models.LeadStageHistory(lead_id=db_lead.id, status=db_lead.status)
    db.add(history)
    db.commit()
    
    # Log Activity
    log_activity(db, user_id, "Created Lead", f"Created lead {db_lead.name}")
    return db_lead

def get_leads(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Lead).offset(skip).limit(limit).all()

def update_lead(db: Session, lead_id: int, lead: schemas.LeadUpdate, user_id: int):
    db_lead = db.query(models.Lead).filter(models.Lead.id == lead_id).first()
    if db_lead:
        update_data = lead.dict(exclude_unset=True)
        
        status_changed = False
        old_status = db_lead.status
        
        for key, value in update_data.items():
            if key == "status" and value != old_status:
                status_changed = True
            setattr(db_lead, key, value)
            
        db.commit()
        db.refresh(db_lead)
        
        if status_changed:
            history = models.LeadStageHistory(lead_id=db_lead.id, status=db_lead.status)
            db.add(history)
            log_activity(db, user_id, "Status Change", f"Moved lead {db_lead.name} to {db_lead.status}")
            db.commit()
            
    return db_lead

def get_lead(db: Session, lead_id: int):
    return db.query(models.Lead).filter(models.Lead.id == lead_id).first()

def create_interaction(db: Session, lead_id: int, interaction: schemas.InteractionCreate, user_id: int):
    db_interaction = models.Interaction(**interaction.dict(), lead_id=lead_id)
    db.add(db_interaction)
    
    db_lead = get_lead(db, lead_id)
    if db_lead:
       log_activity(db, user_id, "Logged Interaction", f"Logged {interaction.type} for {db_lead.name}")
       
    db.commit()
    db.refresh(db_interaction)
    return db_interaction
