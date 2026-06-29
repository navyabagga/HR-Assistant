import os
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from tools.excel_db import add_escalation
from tools.email_tool import send_escalation_notice
from dotenv import load_dotenv

load_dotenv()

_llm = None

ESCALATION_DETECT_PROMPT = ChatPromptTemplate.from_template(
    """Analyze this HR query: "{query}"

Does this need immediate HR escalation?
- YES if it involves: harassment, bullying, discrimination, safety danger, payroll emergency, serious complaints, legal threats, whistleblowing, manager misconduct
- NO if it involves: general policy questions, leave inquiries, greetings, or routine HR information

Answer ONLY with: YES or NO"""
)

DEPARTMENT_CLASSIFY_PROMPT = ChatPromptTemplate.from_template(
    """This HR query needs escalation: "{query}"

Which department should handle it?
- Payroll: payment, salary, wage issues
- Compliance: harassment, discrimination, bullying, ethics, legal
- General HR: safety emergencies, serious complaints, or other urgent matters

Answer ONLY with the department name: Payroll, Compliance, or General HR"""
)

RESPONDER_PROMPT = ChatPromptTemplate.from_template(
    """You are a helpful HR support assistant.

Chat history:
{history}

The employee has sent the following message. Provide a helpful, empathetic, and professional response.
If the topic is sensitive, reassure them that their concern has been escalated to HR.

Employee Query: {query}

Response:"""
)


def get_llm():
    global _llm
    if _llm is None:
        _llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            api_key=os.getenv("GROQ_API_KEY"),
        )
    return _llm


def _history_as_text(history: list) -> str:
    if not history:
        return "None"
    lines = []
    for turn in history[-6:]:
        role = turn.get("role", "user").upper()
        lines.append(f"{role}: {turn.get('content', '')}")
    return "\n".join(lines)


def _detect_escalation(query: str) -> bool:
    chain = ESCALATION_DETECT_PROMPT | get_llm()
    result = chain.invoke({"query": query}).content.strip().upper()
    return "YES" in result


def _classify_department(query: str) -> str:
    chain = DEPARTMENT_CLASSIFY_PROMPT | get_llm()
    result = chain.invoke({"query": query}).content.strip()
    valid = {"Payroll", "Compliance", "General HR"}
    return result if result in valid else "General HR"


def run_responder_agent(query: str, employee_id: str = "Unknown",
                        history: list = None, force_escalate: bool = False) -> str:
    history = history or []
    llm = get_llm()

    # Use LLM to detect if escalation is needed (or forced by orchestrator)
    needs_escalation = force_escalate or _detect_escalation(query)

    escalation_id = None
    department = None

    if needs_escalation:
        department = _classify_department(query)
        hr_email = os.getenv("HR_NOTIFY_EMAIL", "")
        escalation_id = add_escalation(
            employee_id=employee_id,
            query_text=query,
            reason=f"LLM classified as requiring escalation — routed to {department}",
            severity="High",
        )
        if hr_email:
            try:
                send_escalation_notice(hr_email, escalation_id, employee_id, query, "High")
            except Exception:
                pass  # always saves to outbox regardless

    chain = RESPONDER_PROMPT | llm
    answer = chain.invoke({
        "query": query,
        "history": _history_as_text(history),
    }).content

    if needs_escalation and escalation_id:
        answer += (
            f"\n\n---\n**Your concern has been escalated to the {department} team "
            f"(Escalation ID: `{escalation_id}`). An HR officer will contact you shortly.**"
        )

    return answer
