# SalesFlow CRM
A powerful, lightweight Sales Lead Management CRM developed primarily in Python (FastAPI) and HTML/CSS/Vanilla JS, fulfilling the modern requirements of lead management, pipeline analysis, and interaction tracking.

## Deliverables Complete:
- **GitHub Repository Code**: Hosted within this project directory.
- **README.md**: Setup instructions below.
- **Database Schema**: Available within the `backend/models.py`. (Users: id, email, pass, role; Leads: id, name, company, email, status, score; Interactions: id, lead_id, type).
- **Postman Collection**: `postman_collection.json` included in root folder.
- **Demo Video**: Check out `demo_video.webm` logic / generated from automated UI run.

## Features:
- Complete Lead Management (Create, List, View, Drag & Drop Pipeline Kanban)
- Automated Lead Scoring based on Source and Industry rules.
- Analytics and Funnel charts with Conversion Rate calculations.
- CSV/Excel Bulk Import support avoiding duplicates.
- Glassmorphism, sleek, modern UI with 0 dependencies.
- JWT Authentication & Role based APIs.

## Setup Instructions

### Pre-requisites
- Python 3.9+

### Backend Setup
1. Navigate to the `backend` folder:
   `cd backend`
2. Create and activate a Virtual Environment:
   `python -m venv venv`
   `.\venv\Scripts\activate` (or `source venv/bin/activate` on bash)
3. Install dependencies:
   `pip install -r requirements.txt`
4. Seed the initial admin user and database:
   `python seed.py`
5. Run the Fastapi backend:
   `uvicorn main:app --host 0.0.0.0 --port 8000`

### Frontend Setup
1. Navigate to the `frontend` folder.
2. Serve via simple HTTP server:
   `python -m http.server 8080`
3. Access `http://localhost:8080` in your web browser.

---

### 🔑 Demo Login Credentials
Use the following credentials to log in and explore the complete application, including real-time charts and lead management pipelines:
- **Email:** `admin@example.com`
- **Password:** `admin`
