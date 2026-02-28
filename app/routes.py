from fastapi import APIRouter, Depends, HTTPException, Form, UploadFile, File, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
import os, shutil

from app.database import get_db
from app.models import Grievance, Admin
from app.schemas import GrievanceUpdate
from app.utils import generate_tracking_id, detect_priority, hash_password, verify_password, should_escalate

router = APIRouter()

UPLOAD_DIR = "static/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ── Student: Submit grievance ──────────────────────────────────────────────────
@router.post("/api/submit")
async def submit_grievance(
    category: str = Form(...),
    description: str = Form(...),
    email: Optional[str] = Form(None),
    is_sensitive: bool = Form(False),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    tracking_id = generate_tracking_id()
    # Ensure uniqueness
    while db.query(Grievance).filter(Grievance.tracking_id == tracking_id).first():
        tracking_id = generate_tracking_id()

    priority = detect_priority(description, is_sensitive)
    file_path = None

    if file and file.filename:
        ext = os.path.splitext(file.filename)[1]
        safe_name = f"{tracking_id}{ext}"
        file_path = os.path.join(UPLOAD_DIR, safe_name)
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

    grievance = Grievance(
        tracking_id=tracking_id,
        category=category,
        description=description,
        email=email,
        is_sensitive=is_sensitive,
        priority=priority,
        file_path=file_path
    )
    db.add(grievance)
    db.commit()
    db.refresh(grievance)
    return {"tracking_id": tracking_id, "priority": priority}

# ── Student: Track grievance ───────────────────────────────────────────────────
@router.get("/api/track/{tracking_id}")
def track_grievance(tracking_id: str, db: Session = Depends(get_db)):
    g = db.query(Grievance).filter(Grievance.tracking_id == tracking_id).first()
    if not g:
        raise HTTPException(status_code=404, detail="Grievance not found")
    # Auto-escalate check
    if should_escalate(g.updated_at, g.submitted_at, g.status):
        g.status = "Escalated"
        db.commit()
        db.refresh(g)
    return {
        "tracking_id": g.tracking_id,
        "category": g.category,
        "status": g.status,
        "priority": g.priority,
        "admin_comment": g.admin_comment,
        "submitted_at": g.submitted_at.isoformat() if g.submitted_at else None,
        "updated_at": g.updated_at.isoformat() if g.updated_at else None,
    }

# ── Admin: Login ───────────────────────────────────────────────────────────────
@router.post("/api/admin/login")
def admin_login(username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    admin = db.query(Admin).filter(Admin.username == username).first()
    if not admin or not verify_password(password, admin.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"success": True, "username": username}

# ── Admin: List all grievances ─────────────────────────────────────────────────
@router.get("/api/admin/grievances")
def list_grievances(
    category: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    db: Session = Depends(get_db)
):
    q = db.query(Grievance)
    if category: q = q.filter(Grievance.category == category)
    if status:   q = q.filter(Grievance.status == status)
    if priority: q = q.filter(Grievance.priority == priority)
    grievances = q.order_by(Grievance.submitted_at.desc()).all()
    return [
        {
            "id": g.id,
            "tracking_id": g.tracking_id,
            "category": g.category,
            "description": g.description[:120] + "..." if len(g.description) > 120 else g.description,
            "priority": g.priority,
            "status": g.status,
            "admin_comment": g.admin_comment,
            "submitted_at": g.submitted_at.isoformat() if g.submitted_at else None,
            "updated_at": g.updated_at.isoformat() if g.updated_at else None,
            "email": g.email,
        }
        for g in grievances
    ]

# ── Admin: Update grievance ────────────────────────────────────────────────────
@router.put("/api/admin/grievances/{grievance_id}")
def update_grievance(grievance_id: int, update: GrievanceUpdate, db: Session = Depends(get_db)):
    g = db.query(Grievance).filter(Grievance.id == grievance_id).first()
    if not g:
        raise HTTPException(status_code=404, detail="Not found")
    if update.status:        g.status = update.status
    if update.admin_comment: g.admin_comment = update.admin_comment
    if update.priority:      g.priority = update.priority
    from datetime import datetime
    g.updated_at = datetime.utcnow()
    db.commit()
    return {"success": True}

# ── Admin: Analytics ───────────────────────────────────────────────────────────
@router.get("/api/admin/analytics")
def analytics(db: Session = Depends(get_db)):
    total = db.query(Grievance).count()
    high_priority = db.query(Grievance).filter(Grievance.priority == "HIGH").count()
    resolved = db.query(Grievance).filter(Grievance.status == "Resolved").count()
    escalated = db.query(Grievance).filter(Grievance.status == "Escalated").count()

    category_counts = db.query(Grievance.category, func.count(Grievance.id)).group_by(Grievance.category).all()
    status_counts = db.query(Grievance.status, func.count(Grievance.id)).group_by(Grievance.status).all()

    return {
        "total": total,
        "high_priority": high_priority,
        "resolved": resolved,
        "escalated": escalated,
        "resolution_rate": round((resolved / total * 100) if total else 0, 1),
        "categories": [{"name": c, "count": n} for c, n in category_counts],
        "statuses": [{"name": s, "count": n} for s, n in status_counts],
    }
