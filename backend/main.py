from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from datetime import datetime, timedelta
from jose import JWTError, jwt
import pandas as pd
import io

import models, schemas, crud
from database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Sales Lead Management CRM API")

SECRET_KEY = "supersecretkey_for_demo_purposes_only"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = crud.get_user_by_email(db, email=email)
    if user is None:
        raise credentials_exception
    return user

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/token")
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = crud.get_user_by_email(db, email=form_data.username)
    if not user or not crud.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer", "role": user.role, "full_name": user.full_name}

@app.post("/users/", response_model=schemas.User)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = crud.get_user_by_email(db, email=user.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    return crud.create_user(db=db, user=user)

@app.get("/users/me/", response_model=schemas.User)
async def read_users_me(current_user: schemas.User = Depends(get_current_user)):
    return current_user

@app.post("/leads/", response_model=schemas.Lead)
def create_lead(lead: schemas.LeadCreate, db: Session = Depends(get_db), current_user: schemas.User = Depends(get_current_user)):
    db_lead = db.query(models.Lead).filter(models.Lead.email == lead.email).first()
    if db_lead:
        raise HTTPException(status_code=400, detail="Lead with this email already exists")
    return crud.create_lead(db=db, lead=lead, user_id=current_user.id)

@app.get("/leads/", response_model=list[schemas.Lead])
def read_leads(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: schemas.User = Depends(get_current_user)):
    leads = crud.get_leads(db, skip=skip, limit=limit)
    return leads

@app.get("/leads/{lead_id}", response_model=schemas.Lead)
def read_lead(lead_id: int, db: Session = Depends(get_db), current_user: schemas.User = Depends(get_current_user)):
    db_lead = crud.get_lead(db, lead_id=lead_id)
    if db_lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    return db_lead

@app.put("/leads/{lead_id}", response_model=schemas.Lead)
def update_lead(lead_id: int, lead: schemas.LeadUpdate, db: Session = Depends(get_db), current_user: schemas.User = Depends(get_current_user)):
    db_lead = crud.update_lead(db, lead_id=lead_id, lead=lead, user_id=current_user.id)
    if db_lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    return db_lead

@app.post("/leads/{lead_id}/interactions/", response_model=schemas.Interaction)
def create_interaction_for_lead(lead_id: int, interaction: schemas.InteractionCreate, db: Session = Depends(get_db), current_user: schemas.User = Depends(get_current_user)):
    db_lead = crud.get_lead(db, lead_id=lead_id)
    if not db_lead:
       raise HTTPException(status_code=404, detail="Lead not found") 
    return crud.create_interaction(db=db, lead_id=lead_id, interaction=interaction, user_id=current_user.id)

@app.get("/analytics/")
def get_analytics(db: Session = Depends(get_db), current_user: schemas.User = Depends(get_current_user)):
    leads = db.query(models.Lead).all()
    total = len(leads)
    
    stages = {"New": 0, "Contacted": 0, "Qualified": 0, "Proposal": 0, "Negotiation": 0, "Won": 0, "Lost": 0}
    for lead in leads:
        if lead.status in stages:
            stages[lead.status] += 1
            
    won = stages.get("Won", 0)
    cr = (won / total * 100) if total > 0 else 0

    # Trend over the last 30 days
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    recent_leads = db.query(models.Lead).filter(models.Lead.created_at >= thirty_days_ago).all()
    
    # Group by date
    trend_data = {}
    for i in range(30, -1, -1):
        d = (datetime.utcnow() - timedelta(days=i)).strftime('%Y-%m-%d')
        trend_data[d] = 0
        
    for lead in recent_leads:
        d = lead.created_at.strftime('%Y-%m-%d')
        if d in trend_data:
            trend_data[d] += 1
            
    trend = [{"date": k, "count": v} for k, v in trend_data.items()]
    
    return {
        "total_leads": total,
        "conversion_rate": round(cr, 2),
        "stages": stages,
        "trend": trend
    }

@app.post("/leads/upload/")
async def upload_leads(file: UploadFile = File(...), db: Session = Depends(get_db), current_user: schemas.User = Depends(get_current_user)):
    contents = await file.read()
    try:
        if file.filename.endswith('.csv'):
            df = pd.read_csv(io.StringIO(contents.decode('utf-8')))
        elif file.filename.endswith('.xlsx'):
            df = pd.read_excel(io.BytesIO(contents))
        else:
            raise HTTPException(status_code=400, detail="Invalid file format")
            
        added = 0
        duplicates = 0
        for _, row in df.iterrows():
            email = row.get("email")
            if not email:
                continue
            
            existing = db.query(models.Lead).filter(models.Lead.email == email).first()
            if existing:
                duplicates += 1
                continue
                
            lead_data = schemas.LeadCreate(
                name=row.get("name", "Unknown"),
                company=row.get("company", "Unknown"),
                email=email,
                phone=row.get("phone"),
                source=row.get("source", "Organic"),
                industry=row.get("industry", "Unknown")
            )
            crud.create_lead(db, lead_data, current_user.id)
            added += 1
            
        return {"message": f"Successfully added {added} leads. {duplicates} duplicates ignored."}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error processing file: {str(e)}")
