"""
Pydantic models for request/response validation.
"""
import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class WebhookPayload(BaseModel):
    """Incoming webhook message payload."""
    message_id: str = Field(..., min_length=1, description="Unique message identifier")
    from_: str = Field(..., alias="from", description="Sender phone number in E.164 format")
    to: str = Field(..., description="Recipient phone number in E.164 format")
    ts: str = Field(..., description="Timestamp in ISO-8601 UTC format with Z suffix")
    text: Optional[str] = Field(None, max_length=4096, description="Message text content")
    
    model_config = {"populate_by_name": True}
    
    @field_validator("from_", "to", mode="before")
    @classmethod
    def validate_phone_number(cls, v: str) -> str:
        if not v or not v.startswith("+"):
            raise ValueError("Phone number must start with +")
        if not re.match(r"^\+\d+$", v):
            raise ValueError("Phone number must be + followed by digits only")
        return v
    
    @field_validator("ts", mode="before")
    @classmethod
    def validate_timestamp(cls, v: str) -> str:
        if not v.endswith("Z"):
            raise ValueError("Timestamp must end with Z (UTC)")
        try:
            datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("Invalid ISO-8601 timestamp format")
        return v


class WebhookResponse(BaseModel):
    status: str = "ok"


class ErrorResponse(BaseModel):
    detail: str


class MessageItem(BaseModel):
    message_id: str
    from_: str = Field(..., alias="from", serialization_alias="from")
    to: str
    ts: str
    text: Optional[str] = None
    model_config = {"populate_by_name": True}


class MessagesResponse(BaseModel):
    data: list[MessageItem]
    total: int
    limit: int
    offset: int


class SenderCount(BaseModel):
    from_: str = Field(..., alias="from", serialization_alias="from")
    count: int
    model_config = {"populate_by_name": True}


class StatsResponse(BaseModel):
    total_messages: int
    senders_count: int
    messages_per_sender: list[SenderCount]
    first_message_ts: Optional[str] = None
    last_message_ts: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
