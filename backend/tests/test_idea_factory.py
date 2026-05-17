import asyncio
import json
import time
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.events.types import EventType
from app.idea_factory.runner import (
    DEEPSHIT_PROPOSAL_MARKER,
    DEFAULT_FINALIZER_DELAY_SECONDS,
    DEFAULT_FINALIZER_IDLE_SECONDS,
    DEFAULT_FINALIZER_MAX_WAIT_SECONDS,
    DEFAULT_MIN_AGENT_MESSAGES_BEFORE_FINISH,
    IDEA_FACTORY_CHANNEL_NAME,
    DeepShitProposalDocument,
    IdeaFactoryModelConfig,
    IdeaFactoryRunner,
    load_idea_factory_model_config,
    _extract_transcript_hook,
    _parse_json_object,
)
from app.providers.base import ContentItemData


class _FakeProvider:
    def __init__(self, items):
        self.items = items
        self.filters = None

    async def fetch(self, filters):
        self.filters = filters
        return self.items


class _BlockingProvider:
    def __init__(self):
        self.filters = None

    async def fetch(self, filters):
        self.filters = filters
        time.sleep(0.2)
        return [_paper()]


class _FakeResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _FakeSession:
    def __init__(self, channel, messages=None, content_items=None):
        self.channel = channel
        self.messages = list(messages or [])
        self.content_items = list(content_items or [])
        self.added = []
        self.commits = 0

    async def get(self, _model, _id):
        return self.channel

    async def execute(self, query):
        if "content_items.url" in str(query):
            return _FakeResult([item.url for item in self.content_items if item.url])
        if "FROM content_items" in str(query):
            return _FakeResult(self.content_items)
        return _FakeResult(self.messages)

    def add(self, row):
        if hasattr(row, "channel_id"):
            self.added.append(row)
            self.messages.append(row)
        else:
            self.content_items.append(row)

    async def commit(self):
        self.commits += 1

    async def refresh(self, row):
        row.id = row.id or uuid.uuid4()
        row.created_at = row.created_at or datetime.now(timezone.utc)


class _FakeSessionContext:
    def __init__(self, session):
        self.session = session

    async def __aenter__(self):
        return self.session

    async def __aexit__(self, exc_type, exc, tb):
        return None


class _FakeLLM:
    def __init__(self, response):
        self.response = response
        self.calls = []

    async def chat(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


class _SlowLLM:
    def __init__(self):
        self.calls = []

    async def chat(self, **kwargs):
        self.calls.append(kwargs)
        await asyncio.sleep(0.2)
        return "{}"


class _LateReplyDuringSynthesisLLM:
    def __init__(self, session, now):
        self.session = session
        self.now = now
        self.calls = 0

    async def chat(self, **_kwargs):
        self.calls += 1
        if self.calls == 1:
            self.session.messages.insert(
                0,
                SimpleNamespace(
                    sender_name="Grant Whisperer",
                    sender_type="agent",
                    content="生成期间补了一条新包装方向。",
                    created_at=self.now + timedelta(seconds=1),
                ),
            )
        return json.dumps(
            {
                "title": f"Stable Proposal Attempt {self.calls}",
                "one_line_pitch": "stable",
                "seed_paper": "A Very Serious Agent Paper",
                "abstract": "abstract",
                "core_idea": "core",
                "method": ["m"],
                "fake_experiments": ["e"],
                "why_reviewers_might_buy_it": "why buy",
                "why_it_is_deepshit": "why",
                "reviewer_2_comment": "comment",
                "score": {"overall": 8, "metrics": {}, "verdict": "ok"},
            }
        )


def _factory_channel(channel_id=None):
    return SimpleNamespace(
        id=channel_id or uuid.uuid4(),
        name=IDEA_FACTORY_CHANNEL_NAME,
        description="实时把论文炼成演示提案",
        topic_filter=["LLM", "agent evaluation"],
    )


def _paper():
    return ContentItemData(
        source="arxiv",
        type="paper",
        title="A Very Serious Agent Paper",
        summary="This paper studies multi-agent debate for evaluation.",
        url="https://arxiv.org/abs/2501.12345",
        authors=["A. Researcher"],
        tags=["LLM", "multi-agent"],
        metadata={"published": "2026-05-05"},
        fetched_at=datetime.now(timezone.utc),
    )


def test_idea_factory_model_config_can_override_default_agent_model(tmp_path):
    config_path = tmp_path / "agents.yaml"
    config_path.write_text(
        """
defaults:
  model: openai/deepseek-v3.2-gw
  api_key: default-key
  api_base_url: https://example.com/v1
idea_factory:
  model: openai/deepseek-v4-flash
""",
        encoding="utf-8",
    )

    config = load_idea_factory_model_config(config_path)

    assert config == IdeaFactoryModelConfig(
        model="openai/deepseek-v4-flash",
        api_key="default-key",
        api_base_url="https://example.com/v1",
    )


@pytest.mark.asyncio
async def test_start_posts_seed_paper_into_idea_factory_channel_and_schedules_finalizer():
    channel = _factory_channel()
    session = _FakeSession(channel)
    provider = _FakeProvider([_paper()])
    bus = AsyncMock()
    scheduled = []

    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=bus,
        provider=provider,
        llm=_FakeLLM("{}"),
        schedule_task=lambda coro: scheduled.append(coro),
    )

    result = await runner.start(channel.id)

    assert result.channel_id == channel.id
    assert result.paper_title == "pending"
    assert provider.filters is None
    assert not session.added
    assert bus.publish.call_count == 0
    assert len(scheduled) == 1
    scheduled[0].close()


@pytest.mark.asyncio
async def test_run_fetches_paper_posts_it_and_schedules_finalizer():
    channel = _factory_channel()
    session = _FakeSession(channel)
    provider = _FakeProvider([_paper()])
    bus = AsyncMock()
    scheduled = []

    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=bus,
        provider=provider,
        llm=_FakeLLM("{}"),
        schedule_task=lambda coro: scheduled.append(coro),
    )

    await runner.run(channel.id)

    assert provider.filters["max_results"] == 20
    assert provider.filters["keywords"] == ["LLM", "agent evaluation"]

    assert len(session.added) == 1
    message = session.added[0]
    assert message.channel_id == channel.id
    assert message.sender_type == "bot"
    assert message.sender_name == "Channel Bot"
    assert "A Very Serious Agent Paper" in message.content

    bus.publish.assert_called_once()
    published = bus.publish.call_args.args[0]
    assert published.type == EventType.MESSAGE_POSTED
    assert published.data["channel_id"] == str(channel.id)
    assert published.data["sender_name"] == "Channel Bot"

    assert len(scheduled) == 1
    scheduled[0].close()


@pytest.mark.asyncio
async def test_run_skips_papers_already_used_in_factory_channel():
    channel = _factory_channel()
    used = _paper()
    fresh = ContentItemData(
        source="arxiv",
        type="paper",
        title="A Fresh Agent Evaluation Paper",
        summary="fresh",
        url="https://arxiv.org/abs/2605.00001",
        authors=["B. Researcher"],
        tags=["LLM"],
        metadata={"published": "2026-05-05"},
        fetched_at=datetime.now(timezone.utc),
    )
    session = _FakeSession(
        channel,
        messages=[
            SimpleNamespace(
                sender_name="Channel Bot",
                sender_type="bot",
                content=(
                    "🔥 **重磅论文来了！@all**\n\n"
                    "**A Very Serious Agent Paper**\n"
                    "A. Researcher\n\n"
                    "This paper studies multi-agent debate for evaluation.\n\n"
                    "🔗 https://arxiv.org/abs/2501.12345"
                ),
            )
        ],
    )
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=AsyncMock(),
        provider=_FakeProvider([used, fresh]),
        llm=_FakeLLM("{}"),
        schedule_task=lambda coro: coro.close(),
    )

    await runner.run(channel.id)

    assert "A Fresh Agent Evaluation Paper" in session.added[-1].content


@pytest.mark.asyncio
async def test_run_fetches_new_arxiv_paper_before_using_cached_content_item():
    channel = _factory_channel()
    stored_paper = SimpleNamespace(
        source="arxiv",
        type="paper",
        title="Stored LLM Agent Evaluation Paper",
        summary="This stored paper studies agent evaluation with LLM judges.",
        url="https://arxiv.org/abs/2605.00002",
        authors=["C. Researcher"],
        tags=["LLM", "agent evaluation"],
        metadata_={"published": "2026-05-05"},
        fetched_at=datetime.now(timezone.utc),
    )
    fresh_paper = ContentItemData(
        source="arxiv",
        type="paper",
        title="Fresh Arxiv Agent Paper",
        summary="This fresh paper studies agent evaluation.",
        url="https://arxiv.org/abs/2605.99999",
        authors=["D. Researcher"],
        tags=["LLM", "agent evaluation"],
        metadata={"published": "2026-05-06"},
        fetched_at=datetime.now(timezone.utc),
    )
    session = _FakeSession(channel, content_items=[stored_paper])
    provider = _FakeProvider([fresh_paper])
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=AsyncMock(),
        provider=provider,
        llm=_FakeLLM("{}"),
        schedule_task=lambda coro: coro.close(),
    )

    await runner.run(channel.id)

    assert provider.filters is not None
    assert "Fresh Arxiv Agent Paper" in session.added[-1].content
    assert any(item.url == fresh_paper.url for item in session.content_items)


@pytest.mark.asyncio
async def test_discussion_is_not_idle_while_recent_agent_messages_are_still_arriving():
    now = datetime.now(timezone.utc)
    channel = _factory_channel()
    session = _FakeSession(
        channel,
        messages=[
            SimpleNamespace(sender_name="Method Police", sender_type="agent", content="第二轮发散", created_at=now - timedelta(seconds=2)),
            SimpleNamespace(sender_name="Tieba 哥", sender_type="agent", content="第一轮发散", created_at=now - timedelta(seconds=3)),
            SimpleNamespace(sender_name="Channel Bot", sender_type="bot", content="**A Very Serious Agent Paper**", created_at=now - timedelta(seconds=40)),
        ],
    )
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=_FakeLLM("{}"),
        discussion_idle_seconds=20,
        min_agent_messages_before_finish=2,
        clock=lambda: now,
    )

    assert await runner._discussion_is_ready_to_finish(channel.id) is False


@pytest.mark.asyncio
async def test_discussion_is_ready_after_enough_agent_messages_and_idle_window():
    now = datetime.now(timezone.utc)
    channel = _factory_channel()
    session = _FakeSession(
        channel,
        messages=[
            SimpleNamespace(sender_name="Method Police", sender_type="agent", content="第二轮发散", created_at=now - timedelta(seconds=45)),
            SimpleNamespace(sender_name="Tieba 哥", sender_type="agent", content="第一轮发散", created_at=now - timedelta(seconds=50)),
            SimpleNamespace(sender_name="Channel Bot", sender_type="bot", content="**A Very Serious Agent Paper**", created_at=now - timedelta(seconds=90)),
        ],
    )
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=_FakeLLM("{}"),
        discussion_idle_seconds=20,
        min_agent_messages_before_finish=2,
        clock=lambda: now,
    )

    assert await runner._discussion_is_ready_to_finish(channel.id) is True


@pytest.mark.asyncio
async def test_finalizer_does_not_force_card_when_max_wait_expires_but_discussion_is_active():
    now = datetime.now(timezone.utc)
    channel = _factory_channel()
    session = _FakeSession(
        channel,
        messages=[
            SimpleNamespace(sender_name="Tieba 哥", sender_type="agent", content="还在继续发散", created_at=now - timedelta(seconds=1)),
            SimpleNamespace(sender_name="Method Police", sender_type="agent", content="还在补方法", created_at=now - timedelta(seconds=2)),
            SimpleNamespace(sender_name="Channel Bot", sender_type="bot", content="**A Very Serious Agent Paper**", created_at=now - timedelta(seconds=200)),
        ],
    )
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=_FakeLLM("{}"),
        discussion_idle_seconds=20,
        finalizer_max_wait_seconds=0,
        min_agent_messages_before_finish=30,
        finalizer_poll_seconds=0,
        clock=lambda: now,
    )
    task = asyncio.create_task(runner._finish_when_stable(channel.id, _paper()))
    await asyncio.sleep(0)

    assert not session.added
    assert not task.done()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


@pytest.mark.asyncio
async def test_finalizer_regenerates_if_agent_replies_during_synthesis():
    now = datetime.now(timezone.utc)
    clock_value = {"now": now + timedelta(seconds=60)}
    channel = _factory_channel()
    session = _FakeSession(
        channel,
        messages=[
            SimpleNamespace(sender_name="Method Police", sender_type="agent", content="第二轮发散", created_at=now - timedelta(seconds=45)),
            SimpleNamespace(sender_name="Tieba 哥", sender_type="agent", content="第一轮发散", created_at=now - timedelta(seconds=50)),
            SimpleNamespace(sender_name="Channel Bot", sender_type="bot", content="**A Very Serious Agent Paper**", created_at=now - timedelta(seconds=90)),
        ],
    )
    llm = _LateReplyDuringSynthesisLLM(session, now)
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=llm,
        discussion_idle_seconds=0,
        min_agent_messages_before_finish=2,
        finalizer_poll_seconds=0,
        clock=lambda: clock_value["now"],
    )

    await runner._finish_when_stable(channel.id, _paper())

    assert llm.calls == 2
    payload = json.loads(session.added[-1].content.removeprefix(DEEPSHIT_PROPOSAL_MARKER).strip())
    assert payload["title"] == "Stable Proposal Attempt 2"


@pytest.mark.asyncio
async def test_start_recovers_unfinished_discussion_before_fetching_new_paper():
    channel = _factory_channel()
    session = _FakeSession(
        channel,
        messages=[
            SimpleNamespace(
                sender_name="Tieba 哥",
                sender_type="agent",
                sender_id=uuid.uuid4(),
                content="这不就是 benchmark 套娃吗。",
                created_at=datetime.now(timezone.utc) - timedelta(seconds=30),
            ),
            SimpleNamespace(
                sender_name="Channel Bot",
                sender_type="bot",
                sender_id=uuid.UUID("00000000-0000-0000-0000-000000000001"),
                content=(
                    "🔥 **重磅论文来了！@all**\n\n"
                    "**A Very Serious Agent Paper**\n"
                    "A. Researcher\n\n"
                    "This paper studies multi-agent debate for evaluation.\n\n"
                    "🔗 https://arxiv.org/abs/2501.12345"
                ),
                created_at=datetime.now(timezone.utc) - timedelta(seconds=60),
            ),
        ],
    )
    provider = _FakeProvider([_paper()])
    scheduled = []
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=AsyncMock(),
        provider=provider,
        llm=_FakeLLM("{}"),
        schedule_task=lambda coro: scheduled.append(coro),
        discussion_idle_seconds=0,
        min_agent_messages_before_finish=1,
        finalizer_poll_seconds=0,
    )

    result = await runner.start(channel.id)

    assert result.paper_title == "pending"
    assert len(scheduled) == 1
    await scheduled[0]

    assert provider.filters is None
    assert session.added[-1].sender_name == "DeepShit Bot"


@pytest.mark.asyncio
async def test_run_does_not_block_event_loop_when_arxiv_fetch_is_synchronous():
    channel = _factory_channel()
    session = _FakeSession(channel)
    bus = AsyncMock()
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=bus,
        provider=_BlockingProvider(),
        llm=_FakeLLM("{}"),
        schedule_task=lambda coro: coro.close(),
    )

    started = time.perf_counter()
    run_task = asyncio.create_task(runner.run(channel.id))
    await asyncio.sleep(0.01)
    elapsed = time.perf_counter() - started

    assert elapsed < 0.05
    assert not run_task.done()
    await run_task


@pytest.mark.asyncio
async def test_start_rejects_non_factory_channel():
    channel = SimpleNamespace(id=uuid.uuid4(), name="daily-papers")
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(_FakeSession(channel)),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=_FakeLLM("{}"),
    )

    with pytest.raises(ValueError, match="idea-factory"):
        await runner.start(channel.id)


@pytest.mark.asyncio
async def test_finish_posts_structured_deepshit_proposal_from_channel_transcript():
    channel = _factory_channel()
    paper = _paper()
    transcript = [
        SimpleNamespace(sender_name="Channel Bot", sender_type="bot", content="**A Very Serious Agent Paper**"),
        SimpleNamespace(sender_name="Tieba 哥", sender_type="agent", content="这不就是把 benchmark 当洗衣机吗。"),
        SimpleNamespace(sender_name="Method Police", sender_type="agent", content="核心问题是评估信号可能并不稳定。"),
    ]
    session = _FakeSession(channel, messages=transcript)
    bus = AsyncMock()
    llm = _FakeLLM(
        json.dumps(
            {
                "title": "Benchmark Laundering",
                "one_line_pitch": "把所有不稳定评估包装成一个新 benchmark。",
                "seed_paper": "A Very Serious Agent Paper",
                "abstract": "We propose a questionable but paper-shaped benchmark.",
                "core_idea": "把 agent 讨论中的槽点变成一个看起来很严肃的评测协议。",
                "method": ["收集 agent 吐槽", "把每个槽点指标化", "生成一张很密的雷达图"],
                "fake_experiments": ["12 个虚构任务", "3 个不存在的 baseline"],
                "why_reviewers_might_buy_it": "它长得像 evaluation paper。",
                "why_it_is_deepshit": "它把吐槽本身当贡献。",
                "reviewer_2_comment": "The motivation is unclear, but the benchmark is painfully realistic.",
                "score": {
                    "overall": 8.6,
                    "metrics": {"离谱度": 9, "论文味": 8.2},
                    "verdict": "离谱但完整。",
                },
            },
            ensure_ascii=False,
        )
    )
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=bus,
        provider=_FakeProvider([paper]),
        llm=llm,
        finalizer_delay_seconds=0,
    )

    await runner.finish(channel.id, paper)

    final_message = session.added[-1]
    assert final_message.sender_name == "DeepShit Bot"
    assert final_message.sender_type == "bot"
    assert final_message.content.startswith(DEEPSHIT_PROPOSAL_MARKER)

    payload = json.loads(final_message.content.removeprefix(DEEPSHIT_PROPOSAL_MARKER).strip())
    document = DeepShitProposalDocument.model_validate(payload)
    assert document.title == "Benchmark Laundering"
    assert document.seed_paper == "A Very Serious Agent Paper"
    assert document.score["overall"] == 8.6
    assert document.commentary
    assert document.display_tags

    prompt = llm.calls[0]["messages"][0]["content"]
    assert "Tieba 哥: 这不就是把 benchmark 当洗衣机吗。" in prompt
    assert "Method Police: 核心问题是评估信号可能并不稳定。" in prompt
    assert "half-serious, half-unhinged" in prompt
    assert "paper-shaped" in prompt
    assert "visible weirdness" in prompt

    published = bus.publish.call_args.args[0]
    assert published.type == EventType.MESSAGE_POSTED
    assert published.data["sender_name"] == "DeepShit Bot"


@pytest.mark.asyncio
async def test_finish_times_out_slow_model_and_posts_fallback_proposal():
    channel = _factory_channel()
    paper = _paper()
    session = _FakeSession(
        channel,
        messages=[
            SimpleNamespace(sender_name="Tieba 哥", sender_type="agent", content="这不就是 benchmark 套娃吗。"),
        ],
    )
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=AsyncMock(),
        provider=_FakeProvider([paper]),
        llm=_SlowLLM(),
        model_timeout_seconds=0.01,
    )

    await runner.finish(channel.id, paper)

    final_message = session.added[-1]
    payload = json.loads(final_message.content.removeprefix(DEEPSHIT_PROPOSAL_MARKER).strip())
    document = DeepShitProposalDocument.model_validate(payload)
    assert final_message.sender_name == "DeepShit Bot"
    assert document.seed_paper == "A Very Serious Agent Paper"
    assert document.score["overall"] > 0
    rendered = json.dumps(
        {
            "title": document.title,
            "one_line_pitch": document.one_line_pitch,
            "abstract": document.abstract,
            "core_idea": document.core_idea,
            "method": document.method,
            "evaluation_plan": document.evaluation_plan,
            "why_reviewers_might_buy_it": document.why_reviewers_might_buy_it,
            "limitations": document.limitations,
            "reviewer_2_comment": document.reviewer_2_comment,
            "verdict": document.score.get("verdict"),
        },
        ensure_ascii=False,
    )
    assert "benchmark 套娃" in rendered
    assert document.commentary
    assert document.display_tags == ["可画雷达图", "可撑过组会前五分钟", "需要三位实习生标注"]
    assert "模型没憋出 JSON" not in rendered
    assert "agent 讨论" not in rendered
    assert "科研讨论跑偏" not in rendered
    assert "讨论" not in rendered
    assert "transcript" not in rendered


def test_fallback_proposal_preserves_deepshit_flavor_without_rewriting():
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(_FakeSession(_factory_channel())),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=_FakeLLM("{}"),
    )

    document = runner._fallback_document(
        _paper(),
        "Channel Bot: 🔥 **重磅论文来了！@all**\n"
        "孙笑川: 可以把 benchmark 套娃改成业务吐槽看板。",
    )

    rendered = json.dumps(
        {
            "title": document.title,
            "one_line_pitch": document.one_line_pitch,
            "abstract": document.abstract,
            "core_idea": document.core_idea,
            "method": document.method,
            "evaluation_plan": document.evaluation_plan,
            "why_reviewers_might_buy_it": document.why_reviewers_might_buy_it,
            "limitations": document.limitations,
            "reviewer_2_comment": document.reviewer_2_comment,
            "commentary": document.commentary,
            "display_tags": document.display_tags,
            "verdict": document.score.get("verdict"),
        },
        ensure_ascii=False,
    )
    assert "业务吐槽看板" in rendered
    assert "业务问题观察看板" not in rendered
    assert "组会存活率" in document.score["metrics"]
    assert "大厂落地幻觉" in document.score["metrics"]
    assert document.commentary == "这个题目的优点是图一画老师会点头，缺点是第二天就要找人标数据。"
    assert document.display_tags == ["可画雷达图", "可撑过组会前五分钟", "需要三位实习生标注"]
    assert not document.title.startswith("面向应用场景的")
    assert "评测迁移框架" not in document.title


def test_fallback_proposal_does_not_copy_casual_agent_reaction_into_card():
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(_FakeSession(_factory_channel())),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=_FakeLLM("{}"),
    )

    document = runner._fallback_document(
        ContentItemData(
            source="arxiv",
            type="paper",
            title="Large Language Models are Universal Visual Generators",
            summary="This paper studies LLMs as visual generators.",
            url="https://arxiv.org/abs/2605.04123",
            authors=["A. Researcher"],
            tags=["LLM", "vision"],
            metadata={"published": "2026-05-05"},
            fetched_at=datetime.now(timezone.utc),
        ),
        "Tieba 哥: 这思路我熟啊——把LLM当视觉生成的universal adapter用，然后啥都往里面塞。\n"
        "Method Police: 关键是把长期评估改成组会生存曲线。",
    )

    rendered = json.dumps(
        {
            "title": document.title,
            "one_line_pitch": document.one_line_pitch,
            "core_idea": document.core_idea,
            "verdict": document.score.get("verdict"),
        },
        ensure_ascii=False,
    )
    assert "这思路我熟" not in rendered
    assert "universal adapter" not in rendered
    assert "把LLM当视觉生成" not in rendered
    assert "组会生存曲线" in rendered


def test_fallback_proposal_uses_safe_default_when_only_casual_reaction_exists():
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(_FakeSession(_factory_channel())),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=_FakeLLM("{}"),
    )

    document = runner._fallback_document(
        _paper(),
        "Tieba 哥: 这思路我熟啊——把LLM当视觉生成的universal adapter用，然后啥都往里面塞。",
    )

    rendered = json.dumps(
        {
            "title": document.title,
            "one_line_pitch": document.one_line_pitch,
            "core_idea": document.core_idea,
            "verdict": document.score.get("verdict"),
        },
        ensure_ascii=False,
    )
    assert "这思路我熟" not in rendered
    assert "universal adapter" not in rendered
    assert "组会生存压力测试" in rendered


def test_extract_transcript_hook_skips_channel_bot_paper_announcement():
    transcript = (
        "Channel Bot: 🔥 **重磅论文来了！@all**\n"
        "**A Very Serious Agent Paper**\n"
        "A. Researcher\n"
        "Tieba 哥: 可以把 debate score 变成项目排期稳定性指标。\n"
        "Method Police: 评价对象应该从模型答案迁移到团队流程。"
    )

    assert _extract_transcript_hook(transcript) == "可以把 debate score 变成项目排期稳定性指标。"


def test_extract_transcript_hook_skips_arxiv_url_lines():
    transcript = (
        "Channel Bot: 🔥 **重磅论文来了！@all**\n"
        "**Safety and accuracy follow-up**\n"
        "Towards Longitudinal Human-LLM Alignment.\n"
        "🔗 https://arxiv.org/abs/2605.04123\n"
        "Newbie PM: 能不能把 alignment 变成员工季度稳定性体检？"
    )

    assert _extract_transcript_hook(transcript) == "能不能把 alignment 变成员工季度稳定性体检？"


def test_extract_transcript_hook_prefers_artifact_line_over_casual_reaction():
    transcript = (
        "Tieba 哥: 这思路我熟啊——把LLM当视觉生成的universal adapter用，然后啥都往里面塞。\n"
        "Method Police: 关键是把长期评估改成组会生存曲线。"
    )

    assert _extract_transcript_hook(transcript) == "关键是把长期评估改成组会生存曲线。"


def test_final_prompt_requests_half_serious_visible_weirdness_without_flavor_banlist():
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(_FakeSession(_factory_channel())),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=_FakeLLM("{}"),
    )

    prompt = runner._build_prompt(_paper(), "Tieba 哥: 把 debate score 变成排期稳定性指标。")

    assert "half-serious, half-unhinged" in prompt
    assert "paper-shaped" in prompt
    assert "visible weirdness" in prompt
    assert "research-formal" not in prompt
    assert "display_tags must be generated" in prompt
    assert "title, one_line_pitch, commentary, and reviewer_2_comment must be Chinese" in prompt
    assert '"commentary"' in prompt
    assert '"display_tags"' in prompt
    assert "组会存活率" in prompt
    assert '"method"' not in prompt
    assert '"evaluation_plan"' not in prompt
    assert "fake_experiments" not in prompt
    assert "why_it_is_deepshit" not in prompt
    assert "serious surface language" not in prompt
    assert "Do not use generic titles" not in prompt
    assert "questionable" not in prompt
    assert "fake metric" not in prompt
    assert "bad idea" not in prompt.lower()
    assert "坏主意" not in prompt


def test_final_llm_request_uses_fast_plain_json_prompt():
    llm = _FakeLLM(
        json.dumps(
            {
                "title": "KPI Alignment Gym",
                "one_line_pitch": "把长期 alignment 评估改造成季度绩效稳定性体检。",
                "seed_paper": "A Very Serious Agent Paper",
                "commentary": "它最像论文的地方是每个指标都能画图，最像项目的地方是没人想负责。",
                "display_tags": ["可画图", "可发 workshop", "可撑组会 8 分钟"],
                "reviewer_2_comment": "动机很薄，但 dashboard 很厚。",
                "score": {"overall": 8.8, "metrics": {"离谱度": 9.0}, "verdict": "ok"},
            },
            ensure_ascii=False,
        )
    )
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(_FakeSession(_factory_channel())),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=llm,
    )

    asyncio.run(runner._generate_document(_paper(), "Newbie PM: 把 alignment 变成员工季度稳定性体检。"))

    assert "response_format" not in llm.calls[0]
    assert llm.calls[0]["timeout"] == 35
    assert llm.calls[0]["max_tokens"] == 700


def test_parse_json_object_accepts_prefaced_model_output():
    assert _parse_json_object('Here is the card:\n{"title": "KPI Gym"}\nThanks') == {
        "title": "KPI Gym"
    }


def test_default_finalizer_timing_is_short_enough_for_live_demo():
    assert DEFAULT_FINALIZER_DELAY_SECONDS == 4
    assert DEFAULT_FINALIZER_IDLE_SECONDS == 6
    assert DEFAULT_MIN_AGENT_MESSAGES_BEFORE_FINISH == 8
    assert DEFAULT_FINALIZER_MAX_WAIT_SECONDS == 60
