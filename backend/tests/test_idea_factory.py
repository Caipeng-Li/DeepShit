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
    DEFAULT_PRESET_FETCH_DELAY_SECONDS,
    DEFAULT_PRESET_STAGE_DELAY_SECONDS,
    FACTORY_AGENT_ORDER,
    FACTORY_PERSONA_AGENT_ORDER,
    IDEA_FACTORY_CHANNEL_NAME,
    DeepShitProposalDocument,
    FactoryAgentRuntime,
    IdeaFactoryModelConfig,
    IdeaFactoryRunner,
    load_idea_factory_model_config,
    _extract_transcript_hook,
    _parse_json_object,
)
from app.providers.base import ContentItemData
from app.idea_factory.presets import PRESETS


@pytest.fixture(autouse=True)
def isolate_run_history(tmp_path, monkeypatch):
    monkeypatch.setattr("app.idea_factory.runner.DEFAULT_RUNS_DIR", tmp_path)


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

    def first(self):
        return self._rows[0] if self._rows else None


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
        if "FROM agent_profiles" in str(query):
            return _FakeResult([])
        if "content_items.url" in str(query):
            return _FakeResult([item.url for item in self.content_items if item.url])
        if "FROM content_items" in str(query):
            return _FakeResult(self.content_items)
        return _FakeResult(self.messages)

    def add(self, row):
        if hasattr(row, "channel_id"):
            self.added.append(row)
            self.messages.insert(0, row)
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


class _SequenceLLM:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    async def chat(self, **kwargs):
        self.calls.append(kwargs)
        if not self.responses:
            raise AssertionError("unexpected LLM call")
        return self.responses.pop(0)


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
        return json.dumps(_proposal_payload(title=f"稳定提案第{self.calls}版"), ensure_ascii=False)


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


def _proposal_payload(title="基于群聊争论的组会生存评测框架"):
    return {
        "title": title,
        "one_line_pitch": "把多智能体争论评估改造成一套可演示的组会生存预测器。",
        "seed_paper": "A Very Serious Agent Paper",
        "abstract": "本提案把种子论文中的多智能体争论评估迁移到组会场景，构建输入、判分和反馈闭环，并计划验证其稳定性。",
        "core_idea": "使用论文中的 multi-agent debate 机制，让多个角色对汇报内容交叉打分并预测组会存活率。",
        "method": [
            "将汇报文本切分为 claim 并构造角色化评审输入",
            "使用 multi-agent debate 聚合相互冲突的评审信号",
            "输出组会生存分数、风险解释和雷达图",
        ],
        "evaluation_plan": [
            "与单一 LLM judge 和随机打分 baseline 对比",
            "评估分数稳定性、人工一致性和校准误差",
            "对角色数量与争论轮次进行消融实验",
        ],
        "why_reviewers_might_buy_it": "问题具体、机制完整，而且能画出非常像论文的雷达图。",
        "limitations": "组会存活率缺少客观真值，可能最终只能让导师本人负责标注。",
        "reviewer_2_comment": "方法看起来异常完整，但我拒绝成为这套系统的标注员。",
        "commentary": "优点是评估闭环非常完整，缺点是明天就得找导师标数据。",
        "display_tags": ["导师即标注员", "可画生存曲线", "适合组会实测"],
        "score": {
            "overall": 8.6,
            "metrics": {
                "离谱度": 9.0,
                "学术伪装度": 8.8,
                "逻辑飞跃优雅度": 8.4,
                "审稿人血压值": 8.9,
                "组会存活率": 42,
                "骗到经费概率": 67,
            },
            "verdict": "离谱，但已经完整到让人担心它真的会被实现。",
        },
    }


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
async def test_start_selects_preset_without_calling_provider_or_llm():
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
        preset_picker=lambda: PRESETS[0],
        schedule_task=lambda coro: scheduled.append(coro),
    )

    result = await runner.start(channel.id)

    assert result.channel_id == channel.id
    assert result.paper_title == PRESETS[0].paper.title
    assert provider.filters is None
    assert not session.added
    assert bus.publish.call_count == 0
    assert len(scheduled) == 1
    scheduled[0].close()


@pytest.mark.asyncio
async def test_run_executes_real_isolated_pipeline_and_posts_complete_report():
    channel = _factory_channel()
    session = _FakeSession(channel)
    provider = _FakeProvider([_paper()])
    bus = AsyncMock()
    llm = _SequenceLLM(
        [
            "📋 论文拆解：\n核心贡献：用 multi-agent debate 做评估。\n技术路线：多个角色交叉判断。\n关键发现：争论能暴露不稳定信号。\n值得延伸的方向：组会风险评估。",
            "把 debate score 接到导师已读不回上，做个回复真伪检测器。",
            "把 debate 装进全球最大的科研项目急救舱，恢复所有快死的 idea，tremendous。",
            "多个 judge 争最后一票，这就是评估的最后一攻。Mamba out。",
            "建议让食堂例汤参加 multi-agent debate，输的那碗负责写 rebuttal。（安详）",
            json.dumps(_proposal_payload(), ensure_ascii=False),
        ]
    )

    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=bus,
        provider=provider,
        llm=llm,
        stage_delay_seconds=0,
        finalizer_delay_seconds=0,
    )

    await runner.run(channel.id)

    assert provider.filters["max_results"] == 20
    assert provider.filters["keywords"] == ["LLM", "agent evaluation"]

    assert [message.sender_name for message in session.added] == [
        "Channel Bot",
        *FACTORY_AGENT_ORDER,
        "DeepShit Bot",
    ]
    assert "A Very Serious Agent Paper" in session.added[0].content
    assert session.added[-1].content.startswith(DEEPSHIT_PROPOSAL_MARKER)
    proposal = json.loads(
        session.added[-1].content.removeprefix(DEEPSHIT_PROPOSAL_MARKER).strip()
    )
    assert proposal["method"]
    assert proposal["evaluation_plan"]
    assert len(proposal["display_tags"]) == 3

    assert bus.publish.call_count == 7
    agent_events = [
        call.args[0]
        for call in bus.publish.call_args_list
        if call.args[0].data["sender_type"] == "agent"
    ]
    assert len(agent_events) == 5
    assert all(event.data["suppress_agent_replies"] is True for event in agent_events)

    comic_prompts = [
        call["messages"][1]["content"]
        for call in llm.calls[1:5]
    ]
    assert all("秦川的专业拆解" in prompt for prompt in comic_prompts)
    assert all("孙笑川:" not in prompt and "特朗普:" not in prompt for prompt in comic_prompts)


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

    paper = await runner._fetch_paper(channel.id, channel)

    assert paper.title == "A Fresh Agent Evaluation Paper"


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

    paper = await runner._fetch_paper(channel.id, channel)

    assert provider.filters is not None
    assert paper.title == "Fresh Arxiv Agent Paper"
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
    assert payload["title"] == "稳定提案第2版"


@pytest.mark.asyncio
async def test_start_replays_fresh_preset_even_if_an_old_run_was_unfinished():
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
        preset_picker=lambda: PRESETS[2],
        preset_fetch_delay_seconds=0,
        preset_stage_delay_seconds=0,
        schedule_task=lambda coro: scheduled.append(coro),
        discussion_idle_seconds=0,
        min_agent_messages_before_finish=1,
        finalizer_poll_seconds=0,
    )

    result = await runner.start(channel.id)

    assert result.paper_title == PRESETS[2].paper.title
    assert len(scheduled) == 1
    await scheduled[0]

    assert provider.filters is None
    assert [message.sender_name for message in session.added] == [
        "Channel Bot",
        *FACTORY_AGENT_ORDER,
        *FACTORY_AGENT_ORDER,
        "DeepShit Bot",
    ]
    assert PRESETS[2].paper.title in session.added[0].content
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
    run_task = asyncio.create_task(runner._fetch_paper(channel.id, channel))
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
        SimpleNamespace(sender_name="孙笑川", sender_type="agent", content="把 debate score 变成导师回复 benchmark。"),
        SimpleNamespace(sender_name="秦川", sender_type="agent", content="核心问题是评估信号可能并不稳定。"),
        SimpleNamespace(sender_name="Channel Bot", sender_type="bot", content="**A Very Serious Agent Paper**"),
    ]
    session = _FakeSession(channel, messages=transcript)
    bus = AsyncMock()
    llm = _FakeLLM(
        json.dumps(_proposal_payload(title="基于争论清洗的导师回复评测协议"), ensure_ascii=False)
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
    assert document.title == "基于争论清洗的导师回复评测协议"
    assert document.seed_paper == "A Very Serious Agent Paper"
    assert document.score["overall"] == 8.6
    assert document.commentary
    assert document.display_tags

    prompt = llm.calls[0]["messages"][0]["content"]
    assert "孙笑川: 把 debate score 变成导师回复 benchmark。" in prompt
    assert "秦川: 核心问题是评估信号可能并不稳定。" in prompt
    assert "完整的 SHIT Journal 风格研究提案" in prompt
    assert '"method"' in prompt
    assert '"evaluation_plan"' in prompt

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
    assert "骗到经费概率" in document.score["metrics"]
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


@pytest.mark.parametrize("name", FACTORY_PERSONA_AGENT_ORDER)
def test_persona_prompts_only_receive_paper_and_qinchuan_breakdown(name):
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(_FakeSession(_factory_channel())),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=_FakeLLM("{}"),
    )
    agent = FactoryAgentRuntime(
        id=uuid.uuid4(),
        name=name,
        personality=f"{name} 的独立人设",
        speaking_style=f"{name} 的独立说话风格",
        model="test-model",
    )

    messages = runner._build_persona_messages(
        agent,
        _paper(),
        "核心贡献：使用 multi-agent debate 做评估。",
    )
    rendered = "\n".join(message["content"] for message in messages)

    assert "A Very Serious Agent Paper" in rendered
    assert "核心贡献：使用 multi-agent debate 做评估。" in rendered
    assert name in rendered
    for other_name in FACTORY_PERSONA_AGENT_ORDER:
        if other_name != name:
            assert other_name not in rendered


def test_persona_validation_rejects_another_agents_signature():
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(_FakeSession(_factory_channel())),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=_FakeLLM("{}"),
    )

    assert runner._persona_reply_is_valid("特朗普", "这是史上最佳的 debate 急救舱，tremendous。")
    assert not runner._persona_reply_is_valid("特朗普", "这球必须 Mamba out，直接绝杀。")
    assert not runner._persona_reply_is_valid("特朗普", "这是全球最大的 debate benchmark。")


def test_final_prompt_requires_complete_grounded_chinese_report():
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(_FakeSession(_factory_channel())),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=_FakeLLM("{}"),
    )

    prompt = runner._build_prompt(_paper(), "Tieba 哥: 把 debate score 变成排期稳定性指标。")

    assert "完整的 SHIT Journal 风格研究提案" in prompt
    assert "不要只写“迁移原方法”这种空话" in prompt
    assert "不得发明种子论文的作者、引用、数据量或已有实验结果" in prompt
    assert "不要把任何角色的姓名、口癖或原句写进正式报告" in prompt
    assert "不要把提案的核心产物写成 benchmark" in prompt
    assert "预测器、模拟器、干预系统" in prompt
    assert "display_tags 必须恰好 3 个" in prompt
    assert '"commentary"' in prompt
    assert '"display_tags"' in prompt
    assert "组会存活率" in prompt
    assert '"method"' in prompt
    assert '"evaluation_plan"' in prompt
    assert "fake_experiments" not in prompt
    assert "why_it_is_deepshit" not in prompt


def test_final_llm_request_uses_fast_plain_json_prompt():
    llm = _FakeLLM(json.dumps(_proposal_payload(), ensure_ascii=False))
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(_FakeSession(_factory_channel())),
        event_bus=AsyncMock(),
        provider=_FakeProvider([_paper()]),
        llm=llm,
    )

    asyncio.run(runner._generate_document(_paper(), "Newbie PM: 把 alignment 变成员工季度稳定性体检。"))

    assert "response_format" not in llm.calls[0]
    assert llm.calls[0]["timeout"] == 60
    assert llm.calls[0]["max_tokens"] == 2000


def test_parse_json_object_accepts_prefaced_model_output():
    assert _parse_json_object('Here is the card:\n{"title": "KPI Gym"}\nThanks') == {
        "title": "KPI Gym"
    }


def test_default_finalizer_timing_is_short_enough_for_live_demo():
    assert DEFAULT_FINALIZER_DELAY_SECONDS == 4
    assert DEFAULT_FINALIZER_IDLE_SECONDS == 6
    assert DEFAULT_MIN_AGENT_MESSAGES_BEFORE_FINISH == 5
    assert DEFAULT_FINALIZER_MAX_WAIT_SECONDS == 60


def test_default_preset_timing_gives_each_demo_beat_room_to_land():
    assert DEFAULT_PRESET_FETCH_DELAY_SECONDS == 4.0
    assert DEFAULT_PRESET_STAGE_DELAY_SECONDS == 2.0


def test_all_demo_presets_are_complete_and_keep_the_factory_agent_order():
    assert len(PRESETS) == 5
    assert len({preset.id for preset in PRESETS}) == len(PRESETS)
    assert len({preset.paper.url for preset in PRESETS}) == len(PRESETS)
    assert all("Attention Is All You Need" not in preset.paper.title for preset in PRESETS)

    for preset in PRESETS:
        document = DeepShitProposalDocument.model_validate(preset.proposal)
        assert [message.sender_name for message in preset.discussion] == list(
            FACTORY_AGENT_ORDER
        ) * 2
        for round_start in (0, len(FACTORY_AGENT_ORDER)):
            round_messages = preset.discussion[
                round_start : round_start + len(FACTORY_AGENT_ORDER)
            ]
            assert "秦川" in round_messages[1].content
            assert "@孙笑川" in round_messages[2].content
            assert "@特朗普" in round_messages[3].content
            assert any(
                marker in round_messages[4].content
                for marker in ("你们", "牢大")
            )
        assert "第二轮" in preset.discussion[5].content
        assert document.seed_paper == preset.paper.title
        rendered = json.dumps(
            {
                "discussion": [message.content for message in preset.discussion],
                "proposal": document.model_dump(),
            },
            ensure_ascii=False,
        ).lower()
        assert "benchmark" not in rendered
        assert "leaderboard" not in rendered
        assert "Attention Is All You Need" not in rendered


@pytest.mark.asyncio
@pytest.mark.parametrize("preset", PRESETS, ids=lambda preset: preset.id)
async def test_every_demo_preset_replays_the_complete_factory_flow(preset):
    channel = _factory_channel()
    session = _FakeSession(channel)
    bus = AsyncMock()
    runner = IdeaFactoryRunner(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=bus,
        provider=_FakeProvider([_paper()]),
        llm=_FakeLLM("{}"),
        preset_fetch_delay_seconds=0,
        preset_stage_delay_seconds=0,
    )

    await runner.run_preset(channel.id, preset)

    assert [message.sender_name for message in session.added] == [
        "Channel Bot",
        *FACTORY_AGENT_ORDER,
        *FACTORY_AGENT_ORDER,
        "DeepShit Bot",
    ]
    assert preset.paper.title in session.added[0].content
    payload = json.loads(
        session.added[-1].content.removeprefix(DEEPSHIT_PROPOSAL_MARKER).strip()
    )
    assert payload["seed_paper"] == preset.paper.title
    assert bus.publish.call_count == 12
