import uuid
import asyncio
import pytest
from unittest.mock import AsyncMock
from app.agents.agent import Agent, AgentConfig
from app.agents.manager import AgentManager
from app.agents.reply_engine import ReplyDecision, ReplyEngine
from app.agents.memory import MemoryManager, MemoryEntry
from app.events.bus import EventBus
from app.events.types import Event, EventType

@pytest.fixture
def agent_config():
    channel = uuid.uuid4()
    return AgentConfig(
        id=uuid.uuid4(), name="Prof. Stern", personality="A rigorous professor", speaking_style="Formal, precise",
        research_interests=["LLM", "transformer"], reply_tendency=0.6, aggression=0.2, humor=0.3, gossip_level=0.1,
        model="claude-sonnet-4-20250514", content_rating="mild", channels=[channel],
    ), channel

@pytest.mark.asyncio
async def test_agent_should_process_when_mentioned(agent_config):
    config, channel = agent_config
    mock_engine = AsyncMock(spec=ReplyEngine)
    agent = Agent(config=config, reply_engine=mock_engine)
    assert agent.should_process(channel, "hello", [config.id]) is True

@pytest.mark.asyncio
async def test_agent_should_not_process_wrong_channel(agent_config):
    config, channel = agent_config
    mock_engine = AsyncMock(spec=ReplyEngine)
    agent = Agent(config=config, reply_engine=mock_engine)
    wrong_channel = uuid.uuid4()
    assert agent.should_process(wrong_channel, "hello", []) is False

def test_memory_manager_importance_order():
    mm = MemoryManager()
    mm.add(MemoryEntry(content="low", memory_type="short", importance=0.1))
    mm.add(MemoryEntry(content="high", memory_type="long", importance=0.9))
    mm.add(MemoryEntry(content="mid", memory_type="mid", importance=0.5))
    result = mm.get_context()
    assert result[0].content == "high"
    assert result[1].content == "mid"
    assert result[2].content == "low"


@pytest.mark.asyncio
async def test_agent_manager_registers_agent_from_config_event():
    bus = EventBus()
    manager = AgentManager(event_bus=bus, llm=AsyncMock())
    agent_id = uuid.uuid4()
    channel_id = uuid.uuid4()

    await bus.publish(
        Event(
            type=EventType.AGENT_CONFIG_CHANGED,
            data={
                "agent_id": str(agent_id),
                "config": {
                    "id": agent_id,
                    "name": "New Agent",
                    "personality": "curious",
                    "speaking_style": "brief",
                    "research_interests": ["LLM"],
                    "reply_tendency": 0.5,
                    "aggression": 0.1,
                    "humor": 0.2,
                    "gossip_level": 0.0,
                    "model": "test-model",
                    "content_rating": "mild",
                    "channels": [channel_id],
                    "is_active": True,
                },
            },
        )
    )
    await asyncio.sleep(0.05)

    assert manager.get_agent(agent_id) is not None


@pytest.mark.asyncio
async def test_scholar_tea_process_message_passes_research_context():
    channel = uuid.uuid4()
    config = AgentConfig(
        id=uuid.uuid4(),
        name="Scholar Tea",
        personality="public intel only",
        speaking_style="cited tea",
        research_interests=["authors", "labs"],
        reply_tendency=0.7,
        aggression=0.2,
        humor=0.7,
        gossip_level=0.8,
        model="test-model",
        content_rating="spicy",
        channels=[channel],
    )
    reply_engine = AsyncMock(spec=ReplyEngine)
    reply_engine.decide_and_reply.return_value = ReplyDecision(
        will_reply=True,
        content="公开资料能看到这个组之前就在做医疗 LLM。",
    )
    researcher = AsyncMock()
    researcher.research.return_value = "Academic source: OpenAlex\nAuthors: Ada Lovelace"
    agent = Agent(config=config, reply_engine=reply_engine, researcher=researcher)

    await agent.process_message(channel, "**Can AI Be a Doctor?**")

    reply_engine.decide_and_reply.assert_awaited_once()
    call = reply_engine.decide_and_reply.await_args.kwargs
    assert "OpenAlex" in call["research_context"]


@pytest.mark.asyncio
async def test_non_scholar_agent_skips_research_context_lookup(agent_config):
    config, channel = agent_config
    reply_engine = AsyncMock(spec=ReplyEngine)
    reply_engine.decide_and_reply.return_value = ReplyDecision(will_reply=False)
    researcher = AsyncMock()
    agent = Agent(config=config, reply_engine=reply_engine, researcher=researcher)

    await agent.process_message(channel, "**Can AI Be a Doctor?**")

    researcher.research.assert_not_called()
    call = reply_engine.decide_and_reply.await_args.kwargs
    assert call["research_context"] == "(no external research)"
