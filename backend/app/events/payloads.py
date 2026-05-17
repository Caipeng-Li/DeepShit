from datetime import datetime
from typing import Any

from app.providers.base import ContentItemData


def _optional_uuid(value: Any) -> str | None:
    return str(value) if value else None


def _optional_uuid_list(values: list[Any] | None) -> list[str] | None:
    return [str(value) for value in values] if values else None


def message_event_data(message: Any, **extra: Any) -> dict[str, Any]:
    data = {
        "id": str(message.id),
        "channel_id": str(message.channel_id),
        "thread_id": _optional_uuid(message.thread_id),
        "sender_type": message.sender_type,
        "sender_id": str(message.sender_id),
        "sender_name": message.sender_name,
        "reply_to": _optional_uuid(message.reply_to),
        "content": message.content,
        "content_items": _optional_uuid_list(message.content_items),
        "created_at": message.created_at.isoformat(),
        "mentions": [],
    }
    data.update(extra)
    return data


def content_item_event_data(item: ContentItemData, **extra: Any) -> dict[str, Any]:
    metadata = getattr(item, "metadata_", None)
    if metadata is None:
        metadata = getattr(item, "metadata", {})
    data = {
        "source": item.source,
        "type": item.type,
        "title": item.title,
        "summary": item.summary,
        "url": item.url,
        "authors": item.authors,
        "tags": item.tags,
        "metadata": metadata,
        "fetched_at": item.fetched_at.isoformat(),
    }
    item_id = getattr(item, "id", None)
    if item_id:
        data["id"] = str(item_id)
    data.update(extra)
    return data


def content_item_from_event_data(data: dict[str, Any]) -> ContentItemData:
    fetched_at = data.get("fetched_at")
    if isinstance(fetched_at, str):
        fetched_at = datetime.fromisoformat(fetched_at)
    elif fetched_at is None:
        fetched_at = datetime.now()

    return ContentItemData(
        source=data["source"],
        type=data["type"],
        title=data["title"],
        summary=data.get("summary"),
        url=data.get("url"),
        authors=data.get("authors") or [],
        tags=data.get("tags") or [],
        metadata=data.get("metadata") or {},
        fetched_at=fetched_at,
    )
