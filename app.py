import streamlit as st
import os
import tempfile
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

from agents.orchestrator import route
from agents.policy_update_agent import run_policy_update_agent

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="HR Assistant",
    page_icon="🤝",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    .intent-badge {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-top: 4px;
    }
    .badge-POLICY_QUERY   { background:#dbeafe; color:#1d4ed8; }
    .badge-LEAVE_REQUEST  { background:#dcfce7; color:#15803d; }
    .badge-GRIEVANCE      { background:#fef9c3; color:#a16207; }
    .badge-GENERAL        { background:#f3e8ff; color:#7e22ce; }
    .badge-POLICY_UPDATE  { background:#fee2e2; color:#b91c1c; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🤝 HR Assistant")
    st.markdown("---")
    st.markdown("### Your Details")
    employee_id = st.text_input("Employee ID", placeholder="e.g. EMP1023")
    employee_name = st.text_input("Your Name", placeholder="e.g. John Doe")
    employee_email = st.text_input("Your Email", placeholder="e.g. john@company.com")
    st.markdown("---")
    st.markdown("**What I can help with:**")
    st.markdown("📋 HR policy questions")
    st.markdown("🏖️ Leave applications")
    st.markdown("📣 Grievance submissions")
    st.markdown("🔔 HR escalations")
    st.markdown("---")
    if st.button("🗑️ Clear Chat"):
        st.session_state.messages = []
        st.rerun()
    st.caption("Powered by Claude · LangChain · FAISS")

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab_chat, tab_admin, tab_db = st.tabs(["💬 HR Chat", "🔐 HR Admin Panel", "📊 Database Viewer"])

# ══════════════════════════════════════════════════════════════════════════════
# CHAT TAB
# ══════════════════════════════════════════════════════════════════════════════
with tab_chat:
    st.title("HR Assistant 🤝")
    st.markdown(
        "Ask me about **HR policies**, **apply for leave**, or **raise a grievance**. "
        "Sensitive issues will be automatically escalated to HR."
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Render chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if "intent" in msg:
                intent = msg["intent"]
                st.markdown(
                    f'<span class="intent-badge badge-{intent}">{intent.replace("_", " ")}</span>',
                    unsafe_allow_html=True,
                )

    # New message input
    if prompt := st.chat_input("Type your message here..."):
        if not employee_id.strip():
            st.warning("Please enter your Employee ID in the sidebar before chatting.")
        else:
            # Prepend name/id/email context so agents can extract it
            context_prefix = ""
            if employee_name.strip() or employee_email.strip():
                context_prefix = (
                    f"[Employee: {employee_name.strip()}, "
                    f"ID: {employee_id.strip()}, "
                    f"Email: {employee_email.strip()}] "
                )

            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    # Pass last 10 turns as history for context-aware responses
                    history = [
                        {"role": m["role"], "content": m["content"]}
                        for m in st.session_state.messages[-10:]
                        if "intent" not in m or True
                    ]
                    intent, response = route(
                        context_prefix + prompt,
                        employee_id.strip(),
                        employee_email.strip(),
                        history,
                    )
                st.markdown(response)
                st.markdown(
                    f'<span class="intent-badge badge-{intent}">{intent.replace("_", " ")}</span>',
                    unsafe_allow_html=True,
                )

            st.session_state.messages.append(
                {"role": "assistant", "content": response, "intent": intent}
            )

# ══════════════════════════════════════════════════════════════════════════════
# ADMIN TAB
# ══════════════════════════════════════════════════════════════════════════════
with tab_admin:
    st.title("HR Admin Panel 🔐")
    st.markdown("Upload an updated HR Policy document. HR credentials required.")
    st.markdown("---")

    col1, col2 = st.columns(2)
    with col1:
        hr_id = st.text_input("HR ID", placeholder="e.g. HR001", key="admin_hr_id")
    with col2:
        hr_pass = st.text_input("Password", type="password", key="admin_hr_pass")

    uploaded_file = st.file_uploader(
        "Upload New Policy Document (PDF only)", type=["pdf"]
    )

    if st.button("Update Policy Document", type="primary"):
        if not hr_id.strip() or not hr_pass.strip():
            st.error("Please enter your HR ID and password.")
        elif uploaded_file is None:
            st.error("Please upload a policy PDF file.")
        else:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(uploaded_file.read())
                tmp_path = tmp.name

            with st.spinner("Verifying credentials and rebuilding index..."):
                result = run_policy_update_agent(hr_id.strip(), hr_pass.strip(), tmp_path)

            os.unlink(tmp_path)

            if "successfully" in result.lower():
                st.success(result)
            else:
                st.error(result)

# ══════════════════════════════════════════════════════════════════════════════
# DATABASE VIEWER TAB
# ══════════════════════════════════════════════════════════════════════════════
with tab_db:
    st.title("Database Viewer 📊")
    st.markdown("View all HR records. Requires HR login.")
    st.markdown("---")

    db_hr_id = st.text_input("HR ID", placeholder="e.g. HR001", key="db_hr_id")
    db_hr_pass = st.text_input("Password", type="password", key="db_hr_pass")

    if st.button("Load Records", type="primary"):
        from tools.excel_db import verify_hr
        if not verify_hr(db_hr_id.strip(), db_hr_pass.strip()):
            st.error("Invalid credentials.")
        else:
            path_map = {
                "Leave Tracker": os.getenv("LEAVE_TRACKER_PATH", "data/leave_tracker.xlsx"),
                "Grievance Tracker": os.getenv("GRIEVANCE_TRACKER_PATH", "data/grievance_tracker.xlsx"),
                "HR Escalation": os.getenv("HR_ESCALATION_PATH", "data/hr_escalation.xlsx"),
            }

            for label, path in path_map.items():
                st.subheader(label)
                if os.path.exists(path):
                    df = pd.read_excel(path)
                    if df.empty:
                        st.info(f"No records yet in {label}.")
                    else:
                        st.dataframe(df, use_container_width=True)
                else:
                    st.info(f"No records yet in {label}.")
