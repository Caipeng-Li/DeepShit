import uuid
from datetime import datetime
from pydantic import BaseModel

class MessageCreate(BaseModel):
    channel_id: uuid.UUID
    content: str
    reply_to: uuid.UUID | None = None
    thread_id: uuid.UUID | None = None

class MessageRead(BaseModel):
    id: uuid.UUID
    channel_id: uuid.UUID
    thread_id: uuid.UUID | None
    sender_type: str
    sender_id: uuid.UUID
    sender_name: str | None = None
    reply_to: uuid.UUID | None
    content: str
    content_items: list[uuid.UUID] | None
    created_at: datetime
    model_config = {"from_attributes": True}
