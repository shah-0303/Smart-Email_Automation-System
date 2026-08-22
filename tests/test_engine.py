from app.engine import EmailClassifierEngine
from app.models import PriorityLevel, EmailCategory

def test_support_classification_and_urgency():
    sender = "client@example.com"
    subject = "URGENT: Production server crash and error in login"
    body = "Our system is broken immediately! Error code TICKET-8891. Please help ASAP!!"

    result = EmailClassifierEngine.process_email(sender, subject, body)
    
    assert result.category == EmailCategory.SUPPORT
    assert result.priority in [PriorityLevel.HIGH, PriorityLevel.CRITICAL]
    assert "TICKET-8891" in result.key_entities
    assert "technical support" in result.draft_response

def test_billing_classification():
    sender = "accounting@corp.com"
    subject = "Invoice query for subscription"
    body = "Here is the payment breakdown for INV-2026-09 amounting to $450.00."

    result = EmailClassifierEngine.process_email(sender, subject, body)

    assert result.category == EmailCategory.BILLING
    assert "INV-2026-09" in result.key_entities
    assert "$450.00" in result.key_entities