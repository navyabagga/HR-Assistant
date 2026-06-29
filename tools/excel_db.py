import uuid
import os
from datetime import datetime
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

LEAVE_PATH = os.getenv("LEAVE_TRACKER_PATH", "data/leave_tracker.xlsx")
GRIEVANCE_PATH = os.getenv("GRIEVANCE_TRACKER_PATH", "data/grievance_tracker.xlsx")
ESCALATION_PATH = os.getenv("HR_ESCALATION_PATH", "data/hr_escalation.xlsx")
CREDENTIALS_PATH = os.getenv("HR_CREDENTIALS_PATH", "data/hr_credentials.xlsx")


def _read(path: str, columns: list) -> pd.DataFrame:
    if os.path.exists(path):
        return pd.read_excel(path)
    return pd.DataFrame(columns=columns)


def _write(df: pd.DataFrame, path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_excel(path, index=False)


# ── Leave ──────────────────────────────────────────────────────────────────────

LEAVE_COLS = [
    "request_id", "employee_id", "employee_name", "employee_email",
    "leave_type", "start_date", "end_date", "reason", "status", "submitted_at",
]


def add_leave_request(employee_id, employee_name, employee_email,
                      leave_type, start_date, end_date, reason) -> str:
    df = _read(LEAVE_PATH, LEAVE_COLS)
    rid = "LV-" + str(uuid.uuid4())[:8].upper()
    row = {
        "request_id": rid,
        "employee_id": employee_id,
        "employee_name": employee_name,
        "employee_email": employee_email,
        "leave_type": leave_type,
        "start_date": start_date,
        "end_date": end_date,
        "reason": reason,
        "status": "Pending",
        "submitted_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    _write(df, LEAVE_PATH)
    return rid


# ── Grievance ─────────────────────────────────────────────────────────────────

GRIEVANCE_COLS = [
    "grievance_id", "employee_id", "employee_name", "employee_email",
    "category", "description", "urgency", "status", "submitted_at",
]


def add_grievance(employee_id, employee_name, employee_email,
                  category, description, urgency="Medium") -> str:
    df = _read(GRIEVANCE_PATH, GRIEVANCE_COLS)
    gid = "GR-" + str(uuid.uuid4())[:8].upper()
    row = {
        "grievance_id": gid,
        "employee_id": employee_id,
        "employee_name": employee_name,
        "employee_email": employee_email,
        "category": category,
        "description": description,
        "urgency": urgency,
        "status": "Open",
        "submitted_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    _write(df, GRIEVANCE_PATH)
    return gid


# ── HR Escalation ─────────────────────────────────────────────────────────────

ESCALATION_COLS = [
    "escalation_id", "employee_id", "query_text", "reason", "severity",
    "status", "created_at",
]


def add_escalation(employee_id, query_text, reason, severity="High") -> str:
    df = _read(ESCALATION_PATH, ESCALATION_COLS)
    eid = "ESC-" + str(uuid.uuid4())[:8].upper()
    row = {
        "escalation_id": eid,
        "employee_id": employee_id,
        "query_text": query_text,
        "reason": reason,
        "severity": severity,
        "status": "Open",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    _write(df, ESCALATION_PATH)
    return eid


# ── HR Credentials ────────────────────────────────────────────────────────────

def verify_hr(hr_id: str, password: str) -> bool:
    import bcrypt
    df = _read(CREDENTIALS_PATH, ["hr_id", "password", "name", "email"])
    row = df[df["hr_id"] == hr_id]
    if row.empty:
        return False
    stored_hash = row.iloc[0]["password"].encode("utf-8")
    return bcrypt.checkpw(password.encode("utf-8"), stored_hash)
