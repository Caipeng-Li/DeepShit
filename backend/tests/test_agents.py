import uuid
import pytest
from unittest.mock import AsyncMock
from app.agents.agent import Agent, AgentConfig
from app.agents.reply_engine import ReplyEngine
from app.agents.memory import MemoryManager, MemoryEntry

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
