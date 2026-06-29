import os
import json
import re
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from tools.excel_db import add_leave_request, add_grievance
from tools.email_tool import send_leave_confirmation, send_grievance_confirmation
from dotenv import load_dotenv

load_dotenv()

_llm = None

EXTRACT_LEAVE_PROMPT = ChatPromptTemplate.from_template(
    """Extract leave request details from the employee message.
Return ONLY a valid JSON object with these exact keys:
employee_name, employee_email, employee_id, leave_type, start_date, end_date, reason

Rules:
- If any field is missing, use "Not provided"
- Dates must be in YYYY-MM-DD format
- leave_type must be one of: Annual, Sick, Casual, Unpaid

Employee message: {message}

JSON:"""
)

EXTRACT_GRIEVANCE_PROMPT = ChatPromptTemplate.from_template(
    """Extract grievance details from the employee message.
Return ONLY a valid JSON object with these exact keys:
employee_name, employee_email, employee_id, category, description, urgency

Rules:
- category must be one of: Harassment, Payroll, Workplace, Other
- urgency must be one of: Low, Medium, High
- If any field is missing, use "Not provided"

Employee message: {message}

JSON:"""
)


def get_llm():
    global _llm
    if _llm is None:
        _llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            api_key=os.getenv("GROQ_API_KEY"),
        )
    return _llm


def _parse_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group())
    raise ValueError("No JSON found in LLM response")


def _save_notification(send_fn, *args) -> str:
    """Always save email as .eml to outbox — no SMTP required."""
    try:
        path = send_fn(*args)
        return f"Email notification saved to `{path}`."
    except Exception as e:
        return f"_(Could not save notification: {e})_"


def run_leave_request(message: str, sidebar_email: str = "") -> str:
    chain = EXTRACT_LEAVE_PROMPT | get_llm()
    raw = chain.invoke({"message": message}).content

    try:
        data = _parse_json(raw)
    except Exception:
        return (
            "I couldn't extract your leave details. Please include:\n"
            "- Your name and employee ID\n"
            "- Leave type (Annual / Sick / Casual / Unpaid)\n"
            "- Start date and end date (YYYY-MM-DD)\n"
            "- Reason for leave"
        )

    email = sidebar_email.strip() or data.get("employee_email", "")
    if email in ("Not provided", ""):
        email = ""

    rid = add_leave_request(
        employee_id=data.get("employee_id", "Unknown"),
        employee_name=data.get("employee_name", "Unknown"),
        employee_email=email,
        leave_type=data.get("leave_type", "Annual"),
        start_date=data.get("start_date", "Not provided"),
        end_date=data.get("end_date", "Not provided"),
        reason=data.get("reason", ""),
    )

    email_status = _save_notification(
        send_leave_confirmation,
        email,
        data.get("employee_name", "Employee"),
        rid,
        data.get("leave_type", "Annual"),
        data.get("start_date", ""),
        data.get("end_date", ""),
    ) if email else "_No email provided — notification skipped._"

    return (
        f"Your leave request has been submitted successfully!\n\n"
        f"- **Request ID:** `{rid}`\n"
        f"- **Leave Type:** {data.get('leave_type')}\n"
        f"- **From:** {data.get('start_date')}  **To:** {data.get('end_date')}\n"
        f"- **Reason:** {data.get('reason')}\n"
        f"- **Status:** Pending\n\n"
        f"{email_status}"
    )


def run_grievance_request(message: str, sidebar_email: str = "") -> str:
    chain = EXTRACT_GRIEVANCE_PROMPT | get_llm()
    raw = chain.invoke({"message": message}).content

    try:
        data = _parse_json(raw)
    except Exception:
        return (
            "I couldn't extract your grievance details. Please include:\n"
            "- Your name and employee ID\n"
            "- Category (Harassment / Payroll / Workplace / Other)\n"
            "- Description of the issue"
        )

    email = sidebar_email.strip() or data.get("employee_email", "")
    if email in ("Not provided", ""):
        email = ""

    gid = add_grievance(
        employee_id=data.get("employee_id", "Unknown"),
        employee_name=data.get("employee_name", "Unknown"),
        employee_email=email,
        category=data.get("category", "Other"),
        description=data.get("description", ""),
        urgency=data.get("urgency", "Medium"),
    )

    email_status = _save_notification(
        send_grievance_confirmation,
        email,
        data.get("employee_name", "Employee"),
        gid,
        data.get("category", "Other"),
    ) if email else "_No email provided — notification skipped._"

    return (
        f"Your grievance has been registered successfully!\n\n"
        f"- **Grievance ID:** `{gid}`\n"
        f"- **Category:** {data.get('category')}\n"
        f"- **Urgency:** {data.get('urgency')}\n"
        f"- **Status:** Open\n\n"
        f"HR will contact you within 2 business days.\n{email_status}"
    )
