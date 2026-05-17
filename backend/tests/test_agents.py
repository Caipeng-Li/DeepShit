import uuid
import asyncio
import pytest
from types import SimpleNamespace
from unittest.mock import AsyncMock
from app.agents.agent import Agent, AgentConfig
from app.agents.manager import (
    DEFAULT_MAX_DISCUSSION_MESSAGES,
    MAX_AGENTS_PER_ROUND,
    AgentManager,
    _DiscussionState,
)
from app.agents.reply_engine import ReplyDecision, ReplyEngine
from app.agents.reply_engine import DECISION_PROMPT_TEMPLATE
from app.agents.memory import MemoryManager, MemoryEntry
from app.events.bus import EventBus
from app.events.types import Event, EventType
from app.idea_factory.runner import DEEPSHIT_BOT_ID
from scripts.seed import DEFAULT_AGENTS

@pytest.fixture
def agent_config():
    channel = uuid.uuid4()
    return AgentConfig(
        id=uuid.uuid4(), name="孙笑川", personality="A sharp forum persona", speaking_style="brief abstract replies",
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
async def test_agent_manager_ignores_deepshit_final_artifact_messages(agent_config):
    config, channel = agent_config
    bus = EventBus()
    manager = AgentManager(event_bus=bus, llm=AsyncMock())
    manager.register_agent(config)
    manager._agent_reply = AsyncMock()

    await manager._on_message_posted(
        Event(
            type=EventType.MESSAGE_POSTED,
            data={
                "channel_id": str(channel),
                "sender_type": "bot",
                "sender_id": str(DEEPSHIT_BOT_ID),
                "sender_name": "DeepShit Bot",
                "content": "final proposal",
                "mentions": [str(config.id)],
            },
        )
    )
    await asyncio.sleep(0.05)

    manager._agent_reply.assert_not_called()


@pytest.mark.asyncio
async def test_legacy_scholar_tea_no_longer_triggers_external_research_lookup():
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
    reply_engine.decide_and_reply.return_value = ReplyDecision(will_reply=True, content="这个旧角色也只参与方向发散。")
    researcher = AsyncMock()
    researcher.research.return_value = "Academic source: OpenAlex\nAuthors: Ada Lovelace"
    agent = Agent(config=config, reply_engine=reply_engine, researcher=researcher)

    await agent.process_message(channel, "**Can AI Be a Doctor?**")

    researcher.research.assert_not_called()
    reply_engine.decide_and_reply.assert_awaited_once()
    call = reply_engine.decide_and_reply.await_args.kwargs
    assert call["research_context"] == "(no external research)"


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


def test_reply_prompt_pushes_agents_toward_deepshit_idea_divergence():
    prompt = DECISION_PROMPT_TEMPLATE.format(
        agent_name="孙笑川",
        personality="internet abstraction and sharp derailment",
        speaking_style="short forum replies that stay concrete",
        research_interests="methodology, evaluation",
        research_context="(no external research)",
        context_messages="Channel Bot: the seed paper uses agent debate for evaluation.\n牢大: this needs a legacy metric, man.",
        memory_context="(no memories)",
    )

    assert "strange paper-group-chat participant" in prompt
    assert "React to the last speaker" in prompt
    assert "one concrete detail from the seed paper or recent conversation" in prompt
    assert "push the idea one step weirder or more paper-shaped" in prompt
    assert "Do not summarize the paper" not in prompt
    assert "Do not all sound academic" not in prompt
    assert "bad research idea" not in prompt.lower()
    assert "坏主意" not in prompt


@pytest.mark.asyncio
async def test_reply_engine_removes_cringey_handoff_openers_from_agent_content():
    llm = AsyncMock()
    llm.chat.return_value = (
        '{"will_reply": true, "tone": "normal", '
        '"content": "行，这需求我接：把 debate score 做成组会生存率看板。", '
        '"delay_seconds": 1.0}'
    )
    engine = ReplyEngine(llm)

    decision = await engine.decide_and_reply(
        agent_name="特朗普",
        personality="maximum confidence and exaggerated salesmanship",
        speaking_style="short overconfident proposals",
        research_interests=["KPI"],
        model="test-model",
        context_messages="Seed paper uses debate score.",
        memory_context="(no memories)",
    )

    assert decision.will_reply is True
    assert decision.content == "把 debate score 做成组会生存率看板。"


def test_default_agent_styles_have_distinct_comedic_roles():
    styles = {
        agent["name"]: f"{agent['personality']}\n{agent['speaking_style']}"
        for agent in DEFAULT_AGENTS
    }

    assert "贴吧" in styles["孙笑川"]
    assert "抽象" in styles["孙笑川"]
    assert "what can I say" in styles["牢大"]
    assert "mamba out" in styles["牢大"]
    assert "tremendous" in styles["特朗普"]
    assert "史上最佳" in styles["特朗普"]
    assert "接化发" in styles["马保国"]
    assert "五连鞭" in styles["马保国"]
    assert "规则漏洞" in styles["张三"]
    assert "评审 loophole" in styles["张三"]
    assert "老夫" in styles["王司徒"]
    assert "破防" in styles["王司徒"]
    assert "芝士雪豹" in styles["丁真"]
    assert "电子烟" in styles["丁真"]


def test_reply_prompt_requires_short_forum_like_messages():
    prompt = DECISION_PROMPT_TEMPLATE.format(
        agent_name="孙笑川",
        personality="sharp but natural",
        speaking_style="short forum replies",
        research_interests="LLM",
        research_context="(no external research)",
        context_messages="paper discussion",
        memory_context="(no memories)",
    )

    assert "Keep it short: one or two chat messages" in prompt
    assert "Do not force catchphrases" in prompt
    assert "personal attacks on authors" in prompt
    assert "需求我接" not in prompt
    assert "我来接" not in prompt
    assert "冷面审稿人" not in prompt


def test_default_agent_styles_do_not_contain_fixed_catchphrase_templates():
    banned_fragments = [
        "常说",
        "喜欢说",
        "花活大于增益",
        "我可能理解错了",
        "从方法论角度来看",
        "这需求我接",
        "需求我接",
        "我来接",
    ]

    for agent in DEFAULT_AGENTS:
        combined = f"{agent['personality']}\n{agent['speaking_style']}"
        for fragment in banned_fragments:
            assert fragment not in combined, f"{agent['name']} contains fixed phrase {fragment}"


def test_reply_prompt_does_not_use_flavor_word_banlist():
    prompt = DECISION_PROMPT_TEMPLATE.format(
        agent_name="丁真",
        personality="pure misreading and concrete innocence",
        speaking_style="occasional 芝士雪豹 and 电子烟 motifs",
        research_interests="misreading, scenario",
        research_context="(no external research)",
        context_messages="paper discussion",
        memory_context="(no memories)",
    )

    banned_instruction_fragments = [
        "bad idea",
        "fake metric",
        "questionable",
        "suspicious",
        "坏主意",
        "坏点子",
        "禁止使用",
        "不得出现",
    ]

    for fragment in banned_instruction_fragments:
        assert fragment not in prompt


class _FakeMessageResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _FakeMessageSession:
    def __init__(self, rows):
        self._rows = rows

    async def execute(self, _query):
        return _FakeMessageResult(self._rows)


class _FakeMessageSessionContext:
    def __init__(self, rows):
        self._session = _FakeMessageSession(rows)

    async def __aenter__(self):
        return self._session

    async def __aexit__(self, exc_type, exc, tb):
        return None


@pytest.mark.asyncio
async def test_agent_manager_loads_recent_channel_context(monkeypatch):
    from app.agents import manager as manager_module

    channel_id = uuid.uuid4()
    rows_newest_first = [
        SimpleNamespace(sender_name="DeepShit Bot", sender_type="bot", content="<!-- deepshit-proposal -->\n{}"),
        SimpleNamespace(sender_name="牢大", sender_type="agent", content="what can I say，这个指标需要 legacy。"),
        SimpleNamespace(sender_name="孙笑川", sender_type="agent", content="这 benchmark 像群聊战力榜。"),
    ]
    monkeypatch.setattr(
        manager_module,
        "async_session",
        lambda: _FakeMessageSessionContext(rows_newest_first),
    )
    manager = AgentManager(event_bus=EventBus(), llm=AsyncMock())

    context = await manager._load_recent_context_messages(channel_id)

    assert context.splitlines() == [
        "孙笑川: 这 benchmark 像群聊战力榜。",
        "牢大: what can I say，这个指标需要 legacy。",
    ]


def test_default_discussion_budget_is_short_enough_for_live_demo():
    discussion = _DiscussionState()

    for _ in range(DEFAULT_MAX_DISCUSSION_MESSAGES):
        discussion.record_reply()

    assert DEFAULT_MAX_DISCUSSION_MESSAGES == 10
    assert MAX_AGENTS_PER_ROUND == 2
    assert discussion.should_stop() is True
