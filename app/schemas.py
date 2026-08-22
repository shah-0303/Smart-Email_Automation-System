from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, ConfigDict
from app.models import PriorityLevel, EmailCategory

class EmailIngestRequest(BaseModel):
    sender: EmailStr
    recipient: EmailStr
    subject: str
    body: str

class EmailAnalysisResult(BaseModel):
    category: EmailCategory
    priority: PriorityLevel
    urgency_score: float
    key_entities: List[str]
    suggested_action: str
    draft_response: str

class EmailRecordResponse(BaseModel):
    id: int
    sender: str
    recipient: str
    subject: str
    category: EmailCategory
    priority: PriorityLevel
    urgency_score: float
    action_required: str
    generated_draft: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class DispatchRequest(BaseModel):
    email_id: int
    custom_draft: Optional[str] = None