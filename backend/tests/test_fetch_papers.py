from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest

from app.events.types import EventType
from app.providers.base import ContentItemData
from tasks.fetch_papers import _fetch


class _FakeSessionContext:
    async def __aenter__(self):
        return object()

    async def __aexit__(self, exc_type, exc, tb):
        return None


class _FakeProvider:
    def __init__(self, items):
        self._items = items

    async def fetch(self, _filters):
        return self._items


@pytest.mark.asyncio
async def test_fetch_papers_publishes_content_arrived_for_new_items():
    content_item_id = "a65c85ed-6d95-44f8-830d-dcf46134f856"
    item = ContentItemData(
        source="arxiv",
        type="paper",
        title="A Fresh Paper",
        summary="new",
        url="https://arxiv.org/abs/1234.5678",
        authors=["A. Researcher"],
        tags=["llm"],
        metadata={"score": 0.9},
        fetched_at=datetime.now(timezone.utc),
    )
    item.id = content_item_id
    provider = _FakeProvider([item])
    fake_bus = AsyncMock()
    persist_new_items = AsyncMock(return_value=[item])

    saved = await _fetch(
        provider=provider,
        session_factory=lambda: _FakeSessionContext(),
        event_bus=fake_bus,
        persist_items=persist_new_items,
    )

    assert saved == 1
    persist_new_items.assert_called_once()
    fake_bus.publish.assert_called_once()
    event = fake_bus.publish.call_args.args[0]
    assert event.type == EventType.CONTENT_ARRIVED
    assert event.data["id"] == content_item_id
    assert event.data["title"] == "A Fresh Paper"
