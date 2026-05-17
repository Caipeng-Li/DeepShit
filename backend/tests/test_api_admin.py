import asyncio
import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.database import get_session
from app.events.types import EventType
from app.main import app, event_bus


class _FakeSession:
    def __init__(self, row):
        self._row = row

    async def get(self, _model, _id):
        return self._row

    async def commit(self):
        return None

    async def refresh(self, _row):
        return None


def _agent_row(agent_id):
    return SimpleNamespace(
        id=agent_id,
        name="Method Police",
        avatar=None,
        personality="rigorous",
        speaking_style="formal",
        research_interests=["llm"],
        reply_tendency=0.6,
        aggression=0.2,
        humor=0.3,
        gossip_level=0.1,
        model="claude-sonnet",
        api_key=None,
        api_base_url=None,
        content_rating="mild",
        channels=[],
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.mark.asyncio
async def test_update_agent_publishes_config_changed_event(client):
    agent_id = uuid.uuid4()
    agent = _agent_row(agent_id)
    handler = AsyncMock()
    original_handlers = list(event_bus._handlers[EventType.AGENT_CONFIG_CHANGED])
    event_bus._handlers[EventType.AGENT_CONFIG_CHANGED] = []
    event_bus.subscribe(EventType.AGENT_CONFIG_CHANGED, handler)

    async def override_get_session():
        yield _FakeSession(agent)

    app.dependency_overrides[get_session] = override_get_session

    try:
        response = await client.patch(
            f"/admin/agents/{agent_id}",
            json={"reply_tendency": 0.9},
        )
        await asyncio.sleep(0.05)
    finally:
        app.dependency_overrides.clear()
        event_bus._handlers[EventType.AGENT_CONFIG_CHANGED] = original_handlers

    assert response.status_code == 200
    handler.assert_called_once()
    event = handler.call_args.args[0]
    assert event.data["agent_id"] == str(agent_id)
    assert event.data["config"]["reply_tendency"] == 0.9
