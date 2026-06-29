# HR Assistant — Multi-Agent AI Application

A conversational HR assistant powered by **LangChain**, **Groq (LLaMA 3.3)**, **FAISS**, and **Streamlit**. Employees can query HR policies, apply for leave, raise grievances, and get escalations handled — all through a chat interface.

---

## Live Demo

Hosted App: https://hr-assistant-fdhmbumdolzpjniqgw86ov.streamlit.app/

---

## Features

| Capability | Description |
|---|---|
| Policy Q&A | Answers questions from the HR policy document using RAG (FAISS + TF-IDF) |
| Leave Application | Submits leave requests and saves them to an Excel tracker |
| Grievance Filing | Logs grievances with category and urgency classification |
| HR Escalation | LLM detects serious issues and routes them to Payroll / Compliance / General HR |
| Policy Update | HR admins can upload a new policy PDF (password protected) |
| Email Outbox | All notifications saved as `.eml` files in the `outbox/` folder |
| Database Viewer | HR admins can view all records (leave, grievance, escalation) in the app |

---

## Tech Stack

| Component | Technology |
|---|---|
| LLM | Groq — LLaMA 3.3 70B Versatile (free tier) |
| Agent Framework | LangChain + LangGraph |
| Embeddings | TF-IDF (scikit-learn) — fully offline, no internet required |
| Vector Store | FAISS |
| Document Loader | PyPDF |
| Databases | Excel (.xlsx) via pandas + openpyxl |
| Email | `.eml` file output (no SMTP required) |
| Frontend | Streamlit |

---

## Setup & Installation

### Prerequisites
- Python 3.10 or higher
- A free Groq API key from [console.groq.com](https://console.groq.com)

### Step 1 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 2 — Configure environment

Create the env file and fill in your Groq API key:

create `.env`:

```env
GROQ_API_KEY=gsk_your_key_here
HR_NOTIFY_EMAIL=hr-team@company.com
```

### Step 3 — Initialise databases

Run once to create all Excel databases with default HR credentials:

```bash
python scripts/init_excel_dbs.py
```

Default HR logins created:
| HR ID | Password |
|---|---|
| HR001 | admin@123 |
| HR002 | hr@pass2 |

### Step 4 — Add the HR policy document

Place your HR policy PDF in:
```
data/HR-Policy-Manual.pdf
```

### Step 5 — Build the FAISS index

The index builds automatically on first query, or run manually:

```bash
python -c "from tools.vector_store import build_index; build_index(); print('Done')"
```

### Step 6 — Launch the app

```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## How to Use

### Employees

1. Enter your **Employee ID**, **Name**, and **Email** in the left sidebar
2. Use the **HR Chat** tab to:
   - Ask policy questions: *"What is the work from home policy?"*
   - Apply for leave: *"I want to apply for sick leave from 1 July to 3 July"*
   - Raise a grievance: *"I want to raise a complaint about my manager"*
   - Sensitive issues (harassment, safety, etc.) are automatically escalated to HR

### HR Admins

Use the **HR Admin Panel** tab to:
- Upload a new HR policy PDF (requires HR ID + password)
- The FAISS index is automatically rebuilt after upload

Use the **Database Viewer** tab to:
- View all leave requests, grievances, and escalations (requires HR login)

---

## Intent Classification

The Orchestrator Agent uses an LLM to classify every message into one of 6 intents:

| Intent | Description | Agent |
|---|---|---|
| `POLICY_QUERY` | Question about HR policy | Policy Agent (RAG) |
| `LEAVE_REQUEST` | Applying for leave | Updation Agent |
| `GRIEVANCE` | Raising a complaint | Updation Agent |
| `HR_ESCALATION` | Serious/urgent concern | Responder Agent (auto-escalate) |
| `POLICY_UPDATE` | Update policy document | Admin Panel only |
| `GENERAL` | Greetings, off-topic | Responder Agent |

---

## Email Notifications

All email notifications are saved as `.eml` files in the `outbox/` folder — no SMTP setup required.

| Event | File naming |
|---|---|
| Leave submitted | `leave_YYYYMMDD_HHMMSS_email.eml` |
| Grievance filed | `grievance_YYYYMMDD_HHMMSS_email.eml` |
| HR escalation | `escalation_YYYYMMDD_HHMMSS_email.eml` |

Open any `.eml` file in **Outlook**, **Thunderbird**, or any email client to view the formatted notification.

---

## Database Schemas

### leave_tracker.xlsx
| Column | Description |
|---|---|
| request_id | Auto-generated ID (e.g. LV-A1B2C3D4) |
| employee_id | Employee ID from sidebar |
| employee_name | Employee name |
| employee_email | Employee email |
| leave_type | Annual / Sick / Casual / Unpaid |
| start_date | Leave start date |
| end_date | Leave end date |
| reason | Reason for leave |
| status | Pending / Approved / Rejected |
| submitted_at | Timestamp |

### grievance_tracker.xlsx
| Column | Description |
|---|---|
| grievance_id | Auto-generated ID (e.g. GR-A1B2C3D4) |
| employee_id | Employee ID |
| category | Harassment / Payroll / Workplace / Other |
| description | Full grievance description |
| urgency | Low / Medium / High |
| status | Open / Under Review / Resolved |
| submitted_at | Timestamp |

### hr_escalation.xlsx
| Column | Description |
|---|---|
| escalation_id | Auto-generated ID (e.g. ESC-A1B2C3D4) |
| employee_id | Employee ID |
| query_text | Original message that triggered escalation |
| reason | Why it was escalated + department |
| severity | High |
| status | Open / Acknowledged / Resolved |
| created_at | Timestamp |

---

## Security Notes

- HR passwords are stored as **bcrypt hashes** — never plaintext
- API keys are stored in `.env` — never commit this file to version control
- Add `.env` to your `.gitignore`

---

## Troubleshooting

| Error | Fix |
|---|---|
| `GROQ_API_KEY not set` | Add your key to `.env` and restart the app |
| `No module named X` | Run `pip install -r requirements.txt` |
| FAISS index not found | Run `python -c "from tools.vector_store import build_index; build_index()"` |
| HR login fails | Run `python scripts/init_excel_dbs.py` to recreate credentials |
| Empty policy answers | Ensure `data/HR-Policy-Manual.pdf` exists and rebuild the FAISS index |

---

## Default Credentials

| Role | ID | Password |
|---|---|---|
| HR Admin | HR001 | admin@123 |
| HR Admin | HR002 | hr@pass2 |

> Change these immediately in production by re-running `scripts/init_excel_dbs.py` with new values.
