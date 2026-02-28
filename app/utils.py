import random
import string
import hashlib
import secrets
from datetime import datetime, timedelta

HIGH_PRIORITY_KEYWORDS = [
    "harassment", "ragging", "unsafe", "discrimination", "emergency",
    "assault", "threat", "violence", "abuse", "danger", "bullying",
    "sexual", "mental health", "suicidal", "attacked", "fear"
]

def generate_tracking_id():
    year = datetime.now().year
    suffix = ''.join(random.choices(string.digits, k=5))
    return f"GRV-{year}-{suffix}"

def detect_priority(description: str, is_sensitive: bool) -> str:
    if is_sensitive:
        return "HIGH"
    desc_lower = description.lower()
    for keyword in HIGH_PRIORITY_KEYWORDS:
        if keyword in desc_lower:
            return "HIGH"
    return "NORMAL"

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    hashed = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}:{hashed}"

def verify_password(plain: str, hashed: str) -> bool:
    try:
        salt, stored_hash = hashed.split(":")
        return hashlib.sha256((salt + plain).encode()).hexdigest() == stored_hash
    except Exception:
        return False

def should_escalate(updated_at, submitted_at, status) -> bool:
    if status in ["Resolved", "Rejected", "Escalated"]:
        return False
    check_date = updated_at or submitted_at
    if check_date and datetime.utcnow() - check_date.replace(tzinfo=None) > timedelta(days=5):
        return True
    return False