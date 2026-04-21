from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

@dataclass
class ContentItemData:
    source: str
    type: str
    title: str
    summary: str | None = None
    url: str | None = None
    authors: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    fetched_at: datetime = field(default_factory=datetime.now)

class ContentProvider(ABC):
    name: str

    @abstractmethod
    async def fetch(self, filters: dict) -> list[ContentItemData]:
        ...

    @abstractmethod
    def get_schedule(self) -> str:
        ...
