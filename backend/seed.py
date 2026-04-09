import random
from datetime import datetime, timedelta
import models, schemas, crud, database
from database import SessionLocal, engine
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")

# Clean slate
models.Base.metadata.drop_all(bind=engine)
models.Base.metadata.create_all(bind=engine)

db = SessionLocal()

try:
    print("Seeding database with analytics data...")

    # 1. Create Users
    hashed_password = pwd_context.hash('admin')
    admin = models.User(email='admin@example.com', full_name='System Admin', role='Admin', hashed_password=hashed_password)
    db.add(admin)
    
    hashed_password_rep = pwd_context.hash('password')
    rep1 = models.User(email='john@example.com', full_name='John Doe', role='Sales Rep', hashed_password=hashed_password_rep)
    rep2 = models.User(email='jane@example.com', full_name='Jane Smith', role='Sales Rep', hashed_password=hashed_password_rep)
    db.add_all([rep1, rep2])
    db.commit()

    users = [admin, rep1, rep2]

    # 2. Historical Dates Setup
    today = datetime.utcnow()
    
    def random_date(days_back=30):
        return today - timedelta(days=random.randint(0, days_back), hours=random.randint(0, 23), minutes=random.randint(0, 59))

    # 3. Create Leads and History
    industries = ["Technology", "Finance", "Healthcare", "Retail", "Construction", "Automotive", "Logistics", "Energy"]
    sources = ["Organic", "Referral", "Paid"]
    statuses = ["New", "Contacted", "Qualified", "Proposal", "Negotiation", "Won", "Lost"]
    interaction_types = ["Email", "Call", "Meeting", "Note"]

    names = ["Alice Smith", "Bob Johnson", "Charlie Davis", "Diana Evans", "Ethan Foster", "Fiona Green", "George Harris", "Hannah Irwin", "Ian Jones", "Julia King", "Kevin Lee", "Laura Martin", "Mike Nelson", "Nina Owens", "Oscar Parker", "Paula Quinn", "Ryan Roberts", "Sam Stevens", "Tina Turner", "Uma Underwood"]

    for i, name in enumerate(names):
        created_date = random_date(60) # Up to 60 days ago
        source = random.choice(sources)
        industry = random.choice(industries)
        
        # Calculate initial score based on source/industry rules in crud.py
        score = 0.0
        if source == "Referral": score += 20
        elif source == "Organic": score += 10
        if industry in ["Technology", "Finance"]: score += 15

        # Determine current status based on how old the lead is
        days_old = (today - created_date).days
        current_status = "New"
        win_loss_reason = None
        
        # progression logic
        if days_old > 2:
            current_status = random.choice(["Contacted", "Qualified"])
        if days_old > 10:
            current_status = random.choice(["Proposal", "Negotiation"])
        if days_old > 20:
            current_status = random.choice(["Won", "Lost", "Negotiation"])

        if current_status == "Lost":
            win_loss_reason = random.choice(["Price too high", "Competitor chosen", "No longer need"])

        lead = models.Lead(
            name=name,
            company=f"{name.split()[0]} Corp",
            email=f"{name.split()[0].lower()}@example.com",
            phone=f"555-01{i:02d}",
            source=source,
            industry=industry,
            status=current_status,
            lead_score=score,
            win_loss_reason=win_loss_reason,
            created_at=created_date
        )
        db.add(lead)
        db.commit()
        db.refresh(lead)

        # Create Lead Stage History
        # Always start with 'New'
        history1 = models.LeadStageHistory(lead_id=lead.id, status="New", entered_at=created_date)
        db.add(history1)
        
        # Add progression history
        if current_status != "New":
            progression_date = created_date + timedelta(days=random.randint(1, days_old))
            history2 = models.LeadStageHistory(lead_id=lead.id, status=current_status, entered_at=progression_date)
            db.add(history2)
            
        # Create Interactions
        num_interactions = random.randint(0, 5)
        for _ in range(num_interactions):
            interaction_date = created_date + timedelta(days=random.randint(0, days_old))
            interaction = models.Interaction(
                lead_id=lead.id,
                type=random.choice(interaction_types),
                notes=f"Discussed {industry} requirements.",
                created_at=interaction_date
            )
            db.add(interaction)
            
            # Log Activity for interaction
            log = models.ActivityLog(
                user_id=random.choice(users).id,
                action="Logged Interaction",
                description=f"Logged {interaction.type} for {lead.name}",
                created_at=interaction_date
            )
            db.add(log)
            
        # Log Activity for lead creation
        log_create = models.ActivityLog(
            user_id=random.choice(users).id,
            action="Created Lead",
            description=f"Created lead {lead.name}",
            created_at=created_date
        )
        db.add(log_create)

    db.commit()
    print("Database seeding completed.")

except Exception as e:
    print('Error:', e)
finally:
    db.close()
