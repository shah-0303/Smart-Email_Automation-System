import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

def test_analyze_preview_endpoint():
    payload = {
        "sender": "john.doe@test.com",
        "recipient": "support@company.com",
        "subject": "Billing issue on order ORDER-7788",
        "body": "There is a wrong charge on my card of $120.00."
    }
    response = client.post("/api/v1/emails/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["category"] == "BILLING"
    assert "ORDER-7788" in data["key_entities"]
    assert "$120.00" in data["key_entities"]

def test_full_ingest_and_dispatch_lifecycle():
    # 1. Ingest email
    payload = {
        "sender": "customer@service.org",
        "recipient": "help@company.com",
        "subject": "Bug report for outage",
        "body": "System outage immediately reported with ticket TICKET-1122!"
    }
    ingest_res = client.post("/api/v1/emails/ingest", json=payload)
    assert ingest_res.status_code == 201
    mail_data = ingest_res.json()
    email_id = mail_data["id"]
    assert mail_data["category"] == "SUPPORT"
    assert mail_data["status"] == "PROCESSED"

    # 2. Query email by ID
    get_res = client.get(f"/api/v1/emails/{email_id}")
    assert get_res.status_code == 200
    assert get_res.json()["subject"] == payload["subject"]

    # 3. Dispatch response
    dispatch_payload = {
        "email_id": email_id,
        "custom_draft": "We are investigating the outage immediately."
    }
    dispatch_res = client.post("/api/v1/emails/dispatch", json=dispatch_payload)
    assert dispatch_res.status_code == 200
    assert dispatch_res.json()["status"] == "DISPATCHED"
    assert dispatch_res.json()["final_draft"] == dispatch_payload["custom_draft"]