import uuid
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.database import get_session
from app.main import app
from app.api.chat import get_event_bus, get_idea_factory_runner
from app.events.types import EventType


class _FakeResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _FakeSession:
    def __init__(self, rows):
        self._rows = rows

    async def execute(self, _query):
        return _FakeResult(self._rows)


class _FakeMessageSession:
    def __init__(self):
        self.message = None

    def add(self, message):
        self.message = message

    async def commit(self):
        return None

    async def refresh(self, message):
        message.id = message.id or uuid.uuid4()
        message.created_at = message.created_at or datetime.now(timezone.utc)


class _FakeDeleteResult:
    def __init__(self, rowcount):
        self.rowcount = rowcount


class _FakeClearMessagesSession:
    def __init__(self, rowcount):
        self.rowcount = rowcount
        self.executed = None
        self.committed = False

    async def execute(self, query):
        self.executed = query
        return _FakeDeleteResult(self.rowcount)

    async def commit(self):
        self.committed = True


class _FakeBus:
    def __init__(self):
        self.events = []

    async def publish(self, event):
        self.events.append(event)


class _FakeIdeaFactoryRunner:
    def __init__(self):
        self.started_channel_id = None

    async def start(self, channel_id):
        self.started_channel_id = channel_id
        return {
            "channel_id": channel_id,
            "paper_title": "A Very Serious Agent Paper",
        }


@pytest.mark.asyncio
async def test_list_public_agents_hides_provider_secrets(client):
    agent = SimpleNamespace(
        id=uuid.uuid4(),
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
        api_key="secret-key",
        api_base_url="https://example.invalid",
        content_rating="mild",
        channels=[],
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    async def override_get_session():
        yield _FakeSession([agent])

    app.dependency_overrides[get_session] = override_get_session

    try:
        response = await client.get("/chat/agents")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": str(agent.id),
            "name": "Method Police",
            "avatar": None,
            "is_active": True,
        }
    ]


@pytest.mark.asyncio
async def test_list_channels_returns_full_channel_contract(client):
    channel = SimpleNamespace(
        id=uuid.uuid4(),
        name="daily-papers",
        description="每日论文讨论",
        topic_filter=["LLM"],
        agent_roster=[],
        content_sources=["arxiv"],
        moderation_level="spicy",
        created_at=datetime.now(timezone.utc),
    )

    async def override_get_session():
        yield _FakeSession([channel])

    app.dependency_overrides[get_session] = override_get_session

    try:
        response = await client.get("/chat/channels")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()[0]["topic_filter"] == ["LLM"]
    assert response.json()[0]["content_sources"] == ["arxiv"]
    assert response.json()[0]["moderation_level"] == "spicy"


@pytest.mark.asyncio
async def test_send_message_publishes_full_message_event_payload(client):
    channel_id = uuid.uuid4()
    fake_bus = _FakeBus()

    async def override_get_session():
        yield _FakeMessageSession()

    def override_get_event_bus():
        return fake_bus

    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[get_event_bus] = override_get_event_bus

    try:
        response = await client.post(
            "/chat/messages",
            json={"channel_id": str(channel_id), "content": "hello"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert len(fake_bus.events) == 1
    assert fake_bus.events[0].type == EventType.USER_MESSAGE
    event_data = fake_bus.events[0].data
    assert event_data["thread_id"] is None
    assert event_data["reply_to"] is None
    assert event_data["content_items"] is None
    assert event_data["sender_name"] == "User"


@pytest.mark.asyncio
async def test_start_idea_factory_run_is_bound_to_channel(client):
    channel_id = uuid.uuid4()
    fake_runner = _FakeIdeaFactoryRunner()

    def override_runner():
        return fake_runner

    app.dependency_overrides[get_idea_factory_runner] = override_runner

    try:
        response = await client.post(f"/chat/channels/{channel_id}/idea-factory/runs")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 202
    assert response.json()["channel_id"] == str(channel_id)
    assert response.json()["paper_title"] == "A Very Serious Agent Paper"
    assert fake_runner.started_channel_id == channel_id


@pytest.mark.asyncio
async def test_clear_channel_messages_deletes_only_requested_channel(client):
    channel_id = uuid.uuid4()
    fake_session = _FakeClearMessagesSession(rowcount=12)

    async def override_get_session():
        yield fake_session

    app.dependency_overrides[get_session] = override_get_session

    try:
        response = await client.delete(f"/chat/channels/{channel_id}/messages")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"deleted": 12}
    assert fake_session.committed is True
    assert channel_id.hex in str(fake_session.executed.compile(compile_kwargs={"literal_binds": True}))
