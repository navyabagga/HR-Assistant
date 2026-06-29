"""
Run once before first launch to initialise all Excel databases.

    python scripts/init_excel_dbs.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import bcrypt
import pandas as pd

os.makedirs("data", exist_ok=True)

# ── HR Credentials ────────────────────────────────────────────────────────────
hr_data = [
    {"hr_id": "HR001", "name": "Alice Johnson", "email": "alice@company.com", "raw": "admin@123"},
    {"hr_id": "HR002", "name": "Bob Smith",     "email": "bob@company.com",   "raw": "hr@pass2"},
]

rows = []
for h in hr_data:
    hashed = bcrypt.hashpw(h["raw"].encode(), bcrypt.gensalt()).decode()
    rows.append({"hr_id": h["hr_id"], "password": hashed, "name": h["name"], "email": h["email"]})

pd.DataFrame(rows).to_excel("data/hr_credentials.xlsx", index=False)
print("Created  data/hr_credentials.xlsx")

# ── Empty trackers ─────────────────────────────────────────────────────────────
trackers = [
    (
        "leave_tracker.xlsx",
        ["request_id", "employee_id", "employee_name", "employee_email",
         "leave_type", "start_date", "end_date", "reason", "status", "submitted_at"],
    ),
    (
        "grievance_tracker.xlsx",
        ["grievance_id", "employee_id", "employee_name", "employee_email",
         "category", "description", "urgency", "status", "submitted_at"],
    ),
    (
        "hr_escalation.xlsx",
        ["escalation_id", "employee_id", "query_text", "reason",
         "severity", "status", "created_at"],
    ),
]

for fname, cols in trackers:
    path = f"data/{fname}"
    pd.DataFrame(columns=cols).to_excel(path, index=False)
    print(f"Created  {path}")

print(
    "\nSetup complete!\n"
    "Next steps:\n"
    "  1. Copy your HR policy PDF to  data/policy_document.pdf\n"
    "  2. Copy .env.example to .env and fill in your API keys\n"
    "  3. Run:  streamlit run app.py\n"
    "\nDefault HR credentials:\n"
    "  HR001 / admin@123\n"
    "  HR002 / hr@pass2"
)
