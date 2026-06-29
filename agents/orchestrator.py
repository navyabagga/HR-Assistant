import os
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from dotenv import load_dotenv

load_dotenv()

_llm = None

ROUTER_PROMPT = ChatPromptTemplate.from_template(
    """You are an intent classifier for an HR assistant.

Chat history:
{history}

User message: "{message}"

Classify into exactly ONE of the following labels:
- POLICY_QUERY      : ask or clarify HR policy content
- POLICY_UPDATE     : user provides new HR policy text to add or update
- LEAVE_REQUEST     : user explicitly wants to raise or submit a leave request
- GRIEVANCE         : user explicitly wants to raise or submit a grievance or complaint
- HR_ESCALATION     : serious or urgent issues requiring HR attention — harassment, discrimination, bullying, payroll dispute, policy violation, safety threat, legal threat, whistleblowing, ethics, manager misconduct
- GENERAL           : greetings, thanks, small talk, non-HR or off-topic queries

IMPORTANT:
- Do NOT classify as LEAVE_REQUEST unless the user explicitly wants to file a request.
- "What is the leave policy?" → POLICY_QUERY, NOT LEAVE_REQUEST.
- Only return the label word, nothing else.

Category:"""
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
        content = turn.get("content", "")
        lines.append(f"{role}: {content}")
    return "\n".join(lines)


def classify_intent(message: str, history: list = None) -> str:
    chain = ROUTER_PROMPT | get_llm()
    result = chain.invoke({
        "message": message,
        "history": _history_as_text(history or []),
    }).content.strip().upper()

    valid = {"POLICY_QUERY", "POLICY_UPDATE", "LEAVE_REQUEST", "GRIEVANCE",
             "HR_ESCALATION", "GENERAL"}
    return result if result in valid else "GENERAL"


def route(message: str, employee_id: str = "Unknown",
          employee_email: str = "", history: list = None) -> tuple:
    """Route a message to the correct agent. Returns (intent, response)."""
    from agents.policy_agent import run_policy_agent
    from agents.policy_update_agent import run_policy_update_agent_chat
    from agents.responder_agent import run_responder_agent
    from agents.updation_agent import run_leave_request, run_grievance_request

    history = history or []
    intent = classify_intent(message, history)

    if intent == "POLICY_QUERY":
        return intent, run_policy_agent(message, history)
    elif intent == "LEAVE_REQUEST":
        return intent, run_leave_request(message, employee_email)
    elif intent == "GRIEVANCE":
        return intent, run_grievance_request(message, employee_email)
    elif intent == "HR_ESCALATION":
        return intent, run_responder_agent(message, employee_id, history, force_escalate=True)
    elif intent == "POLICY_UPDATE":
        return intent, (
            "Policy updates require HR authentication. "
            "Please use the **HR Admin Panel** tab to upload an updated policy document."
        )
    else:
        return intent, run_responder_agent(message, employee_id, history)
