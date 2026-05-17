import uuid
from datetime import datetime
from pydantic import BaseModel, Field

class AgentProfileCreate(BaseModel):
    name: str
    personality: str
    speaking_style: str
    research_interests: list[str] | None = None
    reply_tendency: float = Field(default=0.5, ge=0.0, le=1.0)
    aggression: float = Field(default=0.3, ge=0.0, le=1.0)
    humor: float = Field(default=0.5, ge=0.0, le=1.0)
    gossip_level: float = Field(default=0.3, ge=0.0, le=1.0)
    model: str
    api_key: str | None = None
    api_base_url: str | None = None
    content_rating: str = "mild"
    channels: list[uuid.UUID] | None = None
    is_active: bool = True

class AgentProfileRead(BaseModel):
    id: uuid.UUID
    name: str
    avatar: str | None
    personality: str
    speaking_style: str
    research_interests: list[str] | None
    reply_tendency: float
    aggression: float
    humor: float
    gossip_level: float
    model: str
    api_key: str | None
    api_base_url: str | None
    content_rating: str
    channels: list[uuid.UUID] | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

class AgentSummaryRead(BaseModel):
    id: uuid.UUID
    name: str
    avatar: str | None
    is_active: bool
    model_config = {"from_attributes": True}

class AgentProfileUpdate(BaseModel):
    name: str | None = None
    personality: str | None = None
    speaking_style: str | None = None
    research_interests: list[str] | None = None
    reply_tendency: float | None = Field(default=None, ge=0.0, le=1.0)
    aggression: float | None = Field(default=None, ge=0.0, le=1.0)
    humor: float | None = Field(default=None, ge=0.0, le=1.0)
    gossip_level: float | None = Field(default=None, ge=0.0, le=1.0)
    model: str | None = None
    api_key: str | None = None
    api_base_url: str | None = None
    content_rating: str | None = None
    channels: list[uuid.UUID] | None = None
    is_active: bool | None = None
