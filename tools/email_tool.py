import os
from email.message import EmailMessage
from datetime import datetime


def _save_eml(to_address: str, subject: str, body: str, tag: str = ""):
    os.makedirs("outbox", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{tag}_{timestamp}_{to_address}.eml".replace("/", "_").replace(":", "-")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = "hr-assistant@company.com"
    msg["To"] = to_address
    msg.set_content(body, subtype="html")

    path = os.path.join("outbox", filename)
    with open(path, "wb") as f:
        f.write(bytes(msg))
    return path


def send_leave_confirmation(employee_email, employee_name, request_id,
                             leave_type, start_date, end_date):
    subject = f"Leave Request Submitted — {request_id}"
    body = f"""
<h3>Dear {employee_name},</h3>
<p>Your <strong>{leave_type}</strong> leave request has been successfully submitted.</p>
<table border="1" cellpadding="6" cellspacing="0">
  <tr><td><b>Request ID</b></td><td>{request_id}</td></tr>
  <tr><td><b>From</b></td><td>{start_date}</td></tr>
  <tr><td><b>To</b></td><td>{end_date}</td></tr>
  <tr><td><b>Status</b></td><td>Pending</td></tr>
</table>
<p>HR will review your request shortly.</p>
<p>Regards,<br><b>HR Assistant</b></p>
"""
    path = _save_eml(employee_email, subject, body, tag="leave")
    return path


def send_grievance_confirmation(employee_email, employee_name, grievance_id, category):
    subject = f"Grievance Registered — {grievance_id}"
    body = f"""
<h3>Dear {employee_name},</h3>
<p>Your grievance under category <strong>{category}</strong> has been registered.</p>
<table border="1" cellpadding="6" cellspacing="0">
  <tr><td><b>Grievance ID</b></td><td>{grievance_id}</td></tr>
  <tr><td><b>Status</b></td><td>Open</td></tr>
</table>
<p>Our HR team will reach out to you within 2 business days.</p>
<p>Regards,<br><b>HR Assistant</b></p>
"""
    path = _save_eml(employee_email, subject, body, tag="grievance")
    return path


def send_escalation_notice(hr_email, escalation_id, employee_id, query, severity):
    subject = f"[{severity.upper()}] HR Escalation — {escalation_id}"
    body = f"""
<h3>HR Escalation Alert</h3>
<table border="1" cellpadding="6" cellspacing="0">
  <tr><td><b>Escalation ID</b></td><td>{escalation_id}</td></tr>
  <tr><td><b>Employee ID</b></td><td>{employee_id}</td></tr>
  <tr><td><b>Severity</b></td><td>{severity}</td></tr>
  <tr><td><b>Query</b></td><td>{query}</td></tr>
</table>
<p>Please review and take immediate action.</p>
"""
    path = _save_eml(hr_email, subject, body, tag="escalation")
    return path
