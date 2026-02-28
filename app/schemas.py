from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class GrievanceCreate(BaseModel):
    category: str
    description: str
    email: Optional[str] = None
    is_sensitive: bool = False

class GrievanceUpdate(BaseModel):
    status: Optional[str] = None
    admin_comment: Optional[str] = None
    priority: Optional[str] = None

class GrievanceOut(BaseModel):
    tracking_id: str
    category: str
    description: str
    priority: str
    status: str
    admin_comment: Optional[str]
    submitted_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True
