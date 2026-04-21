import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel

class ContentItemRead(BaseModel):
    id: uuid.UUID
    source: str
    type: str
    title: str
    summary: str | None
    url: str | None
    authors: list[str] | None
    tags: list[str] | None
    metadata: dict[str, Any] | None
    fetched_at: datetime
    model_config = {"from_attributes": True}
