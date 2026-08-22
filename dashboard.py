import streamlit as st
import requests

API_BASE_URL = "http://127.0.0.1:8000/api/v1"

st.set_page_config(page_title="Smart Email Assistant", layout="wide")

st.title("📧 Smart Email Automation & Triage Dashboard")
st.markdown("Monitor real-time inbound email triage, adjust urgency priorities, and approve automated drafts.")

# --- Sidebar: Ingest New Email ---
with st.sidebar:
    st.header("📥 Ingest New Email")
    with st.form("ingest_form", clear_on_submit=True):
        sender = st.text_input("Sender Email", value="client@enterprise.com")
        recipient = st.text_input("Recipient Email", value="support@company.com")
        subject = st.text_input("Subject", value="Urgent payment issue for INV-2026-99")
        body = st.text_area("Body", value="We have a critical payment failure on invoice INV-2026-99 for $1,250.00. Please fix immediately!")
        submitted = st.form_submit_button("Ingest & Triage")

        if submitted:
            payload = {
                "sender": sender,
                "recipient": recipient,
                "subject": subject,
                "body": body
            }
            try:
                res = requests.post(f"{API_BASE_URL}/emails/ingest", json=payload)
                if res.status_code == 201:
                    st.success("Email triaged and persisted!")
                    st.rerun()
                else:
                    st.error(f"Error: {res.text}")
            except Exception as e:
                st.error(f"Failed to connect to API: {e}")

# --- Main Section: Fetch All Emails ---
try:
    response = requests.get(f"{API_BASE_URL}/emails")
    emails = response.json() if response.status_code == 200 else []
except Exception as e:
    st.warning("⚠️ FastAPI backend is offline. Start it with `uvicorn app.main:app --reload`.")
    emails = []

# --- Summary Metrics ---
col1, col2, col3, col4 = st.columns(4)
total = len(emails)
critical_count = sum(1 for e in emails if e.get("priority") == "CRITICAL")
high_count = sum(1 for e in emails if e.get("priority") == "HIGH")
dispatched_count = sum(1 for e in emails if e.get("status") == "DISPATCHED")

col1.metric("Total Emails", total)
col2.metric("Critical Urgency", critical_count)
col3.metric("High Priority", high_count)
col4.metric("Dispatched / Handled", dispatched_count)

st.divider()

# --- Email Queue View ---
if not emails:
    st.info("No emails in the inbox. Use the sidebar to ingest a test email.")
else:
    st.subheader("📬 Triaged Inbox Queue")
    for mail in emails:
        priority_color = {
            "CRITICAL": "red",
            "HIGH": "orange",
            "MEDIUM": "blue",
            "LOW": "gray"
        }.get(mail.get("priority"), "gray")

        email_id = mail.get("id")
        category = mail.get("category", "INQUIRY")
        subject_txt = mail.get("subject", "No Subject")
        priority_txt = mail.get("priority", "LOW")
        status_txt = mail.get("status", "PROCESSED")

        with st.expander(f"[{category}] {subject_txt} — Priority: :{priority_color}[{priority_txt}] (Status: {status_txt})"):
            c1, c2 = st.columns([1, 1])
            with c1:
                st.markdown(f"**From:** `{mail.get('sender')}`")
                st.markdown(f"**To:** `{mail.get('recipient')}`")
                st.markdown(f"**Urgency Score:** `{mail.get('urgency_score')}`")
                st.markdown(f"**Action Required:** `{mail.get('action_required')}`")
                st.text_area(
                    "Original Body", 
                    value=mail.get("raw_body", "(Content stored in DB)"), 
                    height=120, 
                    disabled=True, 
                    key=f"body_view_{email_id}"
                )

            with c2:
                st.markdown("**Suggested Automated Draft:**")
                draft_text = st.text_area(
                    "Edit Draft Response", 
                    value=mail.get("generated_draft", ""), 
                    height=140, 
                    key=f"draft_edit_{email_id}"
                )
                
                if status_txt != "DISPATCHED":
                    if st.button("Approve & Dispatch Response", key=f"btn_dispatch_{email_id}"):
                        dispatch_res = requests.post(
                            f"{API_BASE_URL}/emails/dispatch",
                            json={"email_id": email_id, "custom_draft": draft_text}
                        )
                        if dispatch_res.status_code == 200:
                            st.success("Draft dispatched successfully!")
                            st.rerun()
                        else:
                            st.error(f"Dispatch failed: {dispatch_res.text}")
                else:
                    st.success("✅ This email has already been dispatched.")