from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.config import settings
from app.database import engine, Base, get_db
from app.models import EmailRecord
from app.schemas import (
    EmailIngestRequest, 
    EmailAnalysisResult, 
    EmailRecordResponse, 
    DispatchRequest
)
from app.engine import EmailClassifierEngine

# Create database tables automatically
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Intelligent Email Classification, Prioritization, and Auto-Response Engine."
)

@app.get("/", tags=["Health"])
def health_check():
    return {
        "status": "online",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION
    }

@app.post("/api/v1/emails/analyze", response_model=EmailAnalysisResult, tags=["Engine"])
def analyze_email_preview(payload: EmailIngestRequest):
    """
    Run stateless analysis on an incoming email without persisting to the database.
    """
    return EmailClassifierEngine.process_email(
        sender=payload.sender,
        subject=payload.subject,
        body=payload.body
    )

@app.post("/api/v1/emails/ingest", response_model=EmailRecordResponse, status_code=status.HTTP_201_CREATED, tags=["Pipeline"])
def ingest_and_process_email(payload: EmailIngestRequest, db: Session = Depends(get_db)):
    """
    Ingest, analyze, classify, formulate draft responses, and persist email records.
    """
    analysis = EmailClassifierEngine.process_email(
        sender=payload.sender,
        subject=payload.subject,
        body=payload.body
    )

    record = EmailRecord(
        sender=payload.sender,
        recipient=payload.recipient,
        subject=payload.subject,
        raw_body=payload.body,
        category=analysis.category,
        priority=analysis.priority,
        urgency_score=analysis.urgency_score,
        action_required=analysis.suggested_action,
        generated_draft=analysis.draft_response,
        status="PROCESSED"
    )

    db.add(record)
    db.commit()
    db.refresh(record)
    return record

@app.get("/api/v1/emails", response_model=List[EmailRecordResponse], tags=["Pipeline"])
def get_all_emails(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    """
    Retrieve stored email records with pagination.
    """
    return db.query(EmailRecord).order_by(EmailRecord.created_at.desc()).offset(skip).limit(limit).all()

@app.get("/api/v1/emails/{email_id}", response_model=EmailRecordResponse, tags=["Pipeline"])
def get_email_by_id(email_id: int, db: Session = Depends(get_db)):
    record = db.query(EmailRecord).filter(EmailRecord.id == email_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Email record not found.")
    return record

@app.post("/api/v1/emails/dispatch", tags=["Dispatch"])
def dispatch_response(payload: DispatchRequest, db: Session = Depends(get_db)):
    """
    Simulate human-in-the-loop dispatching of an approved or edited email draft.
    """
    record = db.query(EmailRecord).filter(EmailRecord.id == payload.email_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Email record not found.")

    if record.status == "DISPATCHED":
        raise HTTPException(status_code=400, detail="Email response has already been dispatched.")

    if payload.custom_draft:
        record.generated_draft = payload.custom_draft

    record.status = "DISPATCHED"
    db.commit()
    db.refresh(record)

    return {
        "message": "Response successfully dispatched.",
        "email_id": record.id,
        "recipient": record.sender,
        "final_draft": record.generated_draft,
        "status": record.status
    }