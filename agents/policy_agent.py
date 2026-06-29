import os
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from tools.vector_store import similarity_search
from dotenv import load_dotenv

load_dotenv()

_llm = None

POLICY_PROMPT = ChatPromptTemplate.from_template(
    """You are an HR Policy Assistant for a company.
Use ONLY the policy context below to answer the employee's question.
If the answer is not in the context, say "This information is not covered in the current HR policy document."

Chat history:
{history}

Policy Context:
{context}

Employee Question: {question}

Provide a clear, professional, and concise answer. If the question refers to something mentioned earlier, use the chat history."""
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


def run_policy_agent(question: str, history: list = None) -> str:
    docs = similarity_search(question, k=4)
    context = "\n\n".join([d.page_content for d in docs])
    chain = POLICY_PROMPT | get_llm()
    response = chain.invoke({
        "context": context,
        "question": question,
        "history": _history_as_text(history or []),
    })
    return response.content
