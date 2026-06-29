import os
import shutil
from tools.excel_db import verify_hr
from tools.vector_store import reload_index
from dotenv import load_dotenv

load_dotenv()

POLICY_PATH = os.getenv("POLICY_DOCUMENT_PATH", "data/HR-Policy-Manual.pdf")


def run_policy_update_agent(hr_id: str, password: str, uploaded_file_path: str) -> str:
    if not verify_hr(hr_id, password):
        return "Authentication failed. Invalid HR ID or password."

    try:
        backup_path = POLICY_PATH + ".bak"
        if os.path.exists(POLICY_PATH):
            shutil.copy2(POLICY_PATH, backup_path)

        os.makedirs(os.path.dirname(POLICY_PATH), exist_ok=True)
        shutil.copy2(uploaded_file_path, POLICY_PATH)
        reload_index()

        return (
            f"Policy document updated successfully by {hr_id}. "
            "Vector index rebuilt. Previous policy backed up."
        )
    except Exception as e:
        if os.path.exists(POLICY_PATH + ".bak"):
            shutil.copy2(POLICY_PATH + ".bak", POLICY_PATH)
        return f"Update failed: {str(e)}. Previous policy restored."


def run_policy_update_agent_chat(message: str) -> str:
    return (
        "Policy updates require HR authentication. "
        "Please use the **HR Admin Panel** tab to upload an updated policy document."
    )
