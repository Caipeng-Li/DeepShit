import uuid
from datetime import datetime
from pydantic import BaseModel

class ChannelCreate(BaseModel):
    name: str
    description: str | None = None
    topic_filter: list[str] | None = None
    agent_roster: list[uuid.UUID] | None = None
    content_sources: list[str] | None = None
    moderation_level: str = "mild"

class ChannelRead(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    topic_filter: list[str] | None
    agent_roster: list[uuid.UUID] | None
    content_sources: list[str] | None
    moderation_level: str
    created_at: datetime
    model_config = {"from_attributes": True}

class ChannelUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    topic_filter: list[str] | None = None
    agent_roster: list[uuid.UUID] | None = None
    content_sources: list[str] | None = None
    moderation_level: str | None = None
