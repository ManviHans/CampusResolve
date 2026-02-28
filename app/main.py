from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import os

from app.database import engine, SessionLocal
from app.models import Base, Admin
from app.utils import hash_password
from app.routes import router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="CampusResolve", docs_url="/api/docs")

# Mount static
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

app.include_router(router)

# Seed default admin
@app.on_event("startup")
def seed_admin():
    db = SessionLocal()
    try:
        if not db.query(Admin).filter(Admin.username == "admin").first():
            db.add(Admin(username="admin", hashed_password=hash_password("admin123")))
            db.commit()
    finally:
        db.close()

# ── Page routes ────────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/submit", response_class=HTMLResponse)
def submit_page(request: Request):
    return templates.TemplateResponse("submit.html", {"request": request})

@app.get("/track", response_class=HTMLResponse)
def track_page(request: Request):
    return templates.TemplateResponse("track.html", {"request": request})

@app.get("/admin/login", response_class=HTMLResponse)
def admin_login_page(request: Request):
    return templates.TemplateResponse("admin_login.html", {"request": request})

@app.get("/admin/dashboard", response_class=HTMLResponse)
def admin_dashboard_page(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})
