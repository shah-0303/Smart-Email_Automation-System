from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Enum as SQLEnum
import enum
from app.database import Base

class PriorityLevel(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class EmailCategory(str, enum.Enum):
    SUPPORT = "SUPPORT"
    BILLING = "BILLING"
    SALES = "SALES"
    INQUIRY = "INQUIRY"
    FEEDBACK = "FEEDBACK"
    SPAM = "SPAM"

class EmailRecord(Base):
    __tablename__ = "email_records"

    id = Column(Integer, primary_key=True, index=True)
    sender = Column(String(255), nullable=False, index=True)
    recipient = Column(String(255), nullable=False)
    subject = Column(String(500), nullable=False)
    raw_body = Column(Text, nullable=False)
    category = Column(SQLEnum(EmailCategory), nullable=False)
    priority = Column(SQLEnum(PriorityLevel), nullable=False)
    urgency_score = Column(Float, nullable=False)
    action_required = Column(String(255), nullable=False)
    generated_draft = Column(Text, nullable=False)
    status = Column(String(50), default="PROCESSED")  # PROCESSED, DISPATCHED, ARCHIVED
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))