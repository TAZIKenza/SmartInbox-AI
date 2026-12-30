from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict

class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)

class MessageIn(BaseModel):
    platform: str
    sender: str = Field(min_length=1, max_length=255)
    subject: str | None = Field(default=None, max_length=255)
    content: str = Field(min_length=1, max_length=20000)
    received_at: datetime
    thread_id: str | None = Field(default=None, max_length=255)

class MessageOut(BaseModel):
    id: str
    platform: str
    sender: str
    subject: str | None
    content: str
    language: str
    is_read: bool
    received_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ReplyRequest(BaseModel):
    tone: str = Field(pattern="^(professional|friendly|formal)$")
    intent: str | None = Field(default=None, pattern="^(accept|decline|clarify)$")

class FeedbackIn(BaseModel):
    analysis_id: str
    corrected_category: str | None = None
    corrected_urgency: str | None = None
    corrected_sentiment: str | None = None
    comment: str | None = Field(default=None, max_length=1000)
