import asyncio
import json
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Coroutine

from pydantic import AliasChoices, BaseModel, Field, field_validator
from sqlalchemy import select

from app.agents.channel_bot import ChannelBot
from app.events.payloads import message_event_data
from app.events.types import Event, EventType
from app.llm.router import LLMRouter
from app.models.agent_profile import AgentProfile
from app.models.channel import Channel
from app.models.content_item import ContentItem
from app.models.message import Message
from app.idea_factory.presets import (
    IdeaFactoryPreset,
    PresetAgentMessage,
    choose_random_preset,
)
from app.providers.arxiv_provider import ArxivProvider
from app.providers.base import ContentItemData


IDEA_FACTORY_CHANNEL_NAME = "idea-factory"
DEEPSHIT_PROPOSAL_MARKER = "<!-- deepshit-proposal -->"
DEEPSHIT_BOT_ID = uuid.UUID("00000000-0000-0000-0000-0000000000d5")
DEEPSHIT_BOT_NAME = "DeepShit Bot"
DEFAULT_IDEA_KEYWORDS = ["LLM", "multi-agent", "self-evolution", "deep research"]
DEFAULT_FINALIZER_DELAY_SECONDS = 4
DEFAULT_FINALIZER_IDLE_SECONDS = 6
DEFAULT_FINALIZER_MAX_WAIT_SECONDS = 60
DEFAULT_FINALIZER_POLL_SECONDS = 2
DEFAULT_MIN_AGENT_MESSAGES_BEFORE_FINISH = 5
DEFAULT_TRANSCRIPT_LIMIT = 40
DEFAULT_PAPER_FETCH_TIMEOUT_SECONDS = 8
DEFAULT_MODEL_TIMEOUT_SECONDS = 60
DEFAULT_PAPER_FETCH_MAX_RESULTS = 20
DEFAULT_STAGE_DELAY_SECONDS = 0.8
DEFAULT_PRESET_FETCH_DELAY_SECONDS = 4.0
DEFAULT_PRESET_STAGE_DELAY_SECONDS = 2.0
DEFAULT_MODEL = "openai/deepseek-v4-flash"
DEFAULT_RUNS_DIR = Path(__file__).resolve().parents[2] / "data" / "runs"
DEFAULT_PROPOSAL_COMMENTARY = (
    "这个题目的优点是图一画老师会点头，"
    "缺点是第二天就要找人标数据。"
)
DEFAULT_PROPOSAL_DISPLAY_TAGS = ["可画雷达图", "可撑过组会前五分钟", "需要三位实习生标注"]

FACTORY_AGENT_ORDER = ("秦川", "孙笑川", "特朗普", "牢大", "奶龙")
FACTORY_PERSONA_AGENT_ORDER = FACTORY_AGENT_ORDER[1:]
FACTORY_AGENT_NAMESPACE = uuid.UUID("00000000-0000-0000-0000-0000000000a6")

FACTORY_ROLE_TASKS = {
    "孙笑川": (
        "从论文的一个具体方法、指标或结论出发，把它拧成一个非常具体的互联网或日常工具。"
        "必须说清谁在什么场景下怎么使用它，像群聊里突然抛出的抽象产品需求。"
    ),
    "特朗普": (
        "选择另一个具体技术点，把它包装成夸张的产品、协议、实验装置或基础设施。"
        "重点是自信地吹大价值，同时保留和种子论文的可见连接；不要再做 benchmark 或排行榜。"
    ),
    "牢大": (
        "抓住一个实验现象、竞争关系或失败模式，用比赛、最后一投或 legacy 叙事把它改造成研究方向。"
        "热血但必须提出一个可做成实验的东西。"
    ),
    "奶龙": (
        "基于一个明确的论文细节给出最短、最平静、最离谱的反转，像一张突然出现的阴间表情包。"
        "不要解释笑点，但要让人看得出它来自这篇论文。"
    ),
}

FACTORY_ROLE_TEMPERATURES = {
    "孙笑川": 0.88,
    "特朗普": 0.8,
    "牢大": 0.78,
    "奶龙": 0.9,
}

FACTORY_FALLBACK_PERSONAS = {
    "秦川": (
        "年轻但学术功底扎实的 AI 研究者，擅长快速拆解贡献、方法、结论与局限。",
        "清晰、专业、简练，像给同行做 briefing。",
    ),
    "孙笑川": (
        "论文群里的贴吧抽象人，擅长把一本正经的 claim 拖进具体荒诞场景。",
        "短、冲、网感强；每次落到一个具体用户、动作或工具。",
    ),
    "特朗普": (
        "极度自信的夸张包装者，会把一个小 claim 吹成改变世界的产品或基础设施。",
        "短句、强断言、最高级，但必须带回一个论文技术点。",
    ),
    "牢大": (
        "过热的 legacy 叙事机，会把实验现象讲成冠军时刻和最后一投。",
        "中英混杂、热血但短，口癖点到为止。",
    ),
    "奶龙": (
        "互联网抽象文化的化身，擅长用最平静的语气说最离谱的话。",
        "抽象、面无表情式幽默，不解释自己的笑点。",
    ),
}

FACTORY_SIGNATURE_MARKERS = {
    "孙笑川": ("典中典", "贴吧味"),
    "特朗普": ("tremendous", "史上最佳", "没人比我更懂"),
    "牢大": ("mamba out", "what can i say", "曼巴"),
    "奶龙": ("（安详）", "(安详)", "😐"),
}

FACTORY_OVERUSED_ARTIFACT_MARKERS = ("benchmark", "leaderboard", "排行榜", "榜单")
FACTORY_DIRECT_INSULT_MARKERS = ("你妈", "他妈", "您妈", "你爹", "傻逼", "弱智")

DEMO_PAPER = ContentItemData(
    source="arxiv",
    type="paper",
    title="Can LLM-Generated Misinformation Be Detected?",
    summary=(
        "We study whether LLM-generated misinformation can be reliably detected "
        "by existing fact-checking pipelines. We construct a benchmark of 12,000 "
        "claims across six domains and evaluate retrieval-augmented verification, "
        "prompting-based self-check, and classifier ensembles. Results show that "
        "detection accuracy drops sharply when the generative model is scaled up, "
        "suggesting an arms-race dynamic between generation and detection."
    ),
    url="https://arxiv.org/abs/2309.13788",
    authors=["Canyu Chen", "Kai Shu"],
    tags=["LLM", "misinformation", "detection", "benchmark"],
    metadata={},
    fetched_at=datetime(2024, 9, 24, tzinfo=timezone.utc),
)


class DeepShitProposalDocument(BaseModel):
    title: str = Field(min_length=4)
    one_line_pitch: str = Field(min_length=8)
    seed_paper: str = Field(min_length=1)
    abstract: str = Field(min_length=20)
    core_idea: str = Field(min_length=12)
    method: list[str] = Field(min_length=3, max_length=5)
    evaluation_plan: list[str] = Field(
        min_length=3,
        max_length=5,
        validation_alias=AliasChoices("evaluation_plan", "fake_experiments"),
    )
    why_reviewers_might_buy_it: str = Field(min_length=8)
    limitations: str = Field(
        min_length=8,
        validation_alias=AliasChoices("limitations", "why_it_is_deepshit"),
    )
    reviewer_2_comment: str = Field(min_length=8)
    score: dict
    commentary: str = Field(min_length=8)
    display_tags: list[str] = Field(min_length=3, max_length=3)

    @field_validator(
        "title",
        "one_line_pitch",
        "seed_paper",
        "abstract",
        "core_idea",
        "why_reviewers_might_buy_it",
        "limitations",
        "reviewer_2_comment",
        "commentary",
        mode="before",
    )
    @classmethod
    def _strip_required_text(cls, value):
        if not isinstance(value, str):
            return value
        return value.strip()

    @field_validator("title")
    @classmethod
    def _require_chinese_title(cls, value: str) -> str:
        if not re.search(r"[\u4e00-\u9fff]", value):
            raise ValueError("proposal title must contain Chinese")
        return value

    @field_validator("method", "evaluation_plan", "display_tags", mode="before")
    @classmethod
    def _clean_required_lists(cls, value):
        if not isinstance(value, list):
            return value
        return [str(item).strip() for item in value if str(item).strip()]

    @field_validator("score")
    @classmethod
    def _validate_score(cls, value: dict) -> dict:
        if not isinstance(value, dict):
            raise ValueError("score must be an object")
        overall = float(value.get("overall", -1))
        if not 0 <= overall <= 10:
            raise ValueError("overall score must be between 0 and 10")
        metrics = value.get("metrics")
        required_metrics = {
            "离谱度": (0, 10),
            "学术伪装度": (0, 10),
            "逻辑飞跃优雅度": (0, 10),
            "审稿人血压值": (0, 10),
            "组会存活率": (0, 100),
            "骗到经费概率": (0, 100),
        }
        if not isinstance(metrics, dict):
            raise ValueError("score.metrics must be an object")
        for name, (lower, upper) in required_metrics.items():
            metric = float(metrics.get(name, -1))
            if not lower <= metric <= upper:
                raise ValueError(f"invalid score metric: {name}")
        if not str(value.get("verdict", "")).strip():
            raise ValueError("score.verdict is required")
        return value


class IdeaFactoryRunStarted(BaseModel):
    channel_id: uuid.UUID
    paper_title: str


@dataclass(frozen=True)
class IdeaFactoryModelConfig:
    model: str = DEFAULT_MODEL
    api_key: str | None = None
    api_base_url: str | None = None


@dataclass(frozen=True)
class FactoryAgentRuntime:
    id: uuid.UUID
    name: str
    personality: str
    speaking_style: str
    model: str
    api_key: str | None = None
    api_base_url: str | None = None


def _agents_yaml_candidates() -> list[Path]:
    return [
        Path("/agents.yaml"),
        Path(__file__).resolve().parents[3] / "agents.yaml",
    ]


def load_idea_factory_model_config(config_path: Path | None = None) -> IdeaFactoryModelConfig:
    path = config_path
    if path is None:
        path = next((candidate for candidate in _agents_yaml_candidates() if candidate.exists()), None)
    if path is None or not path.exists():
        return IdeaFactoryModelConfig()

    import yaml

    with open(path, encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}

    defaults = config.get("defaults", {}) or {}
    idea_factory = config.get("idea_factory", {}) or {}
    return IdeaFactoryModelConfig(
        model=idea_factory.get("model", defaults.get("model", DEFAULT_MODEL)),
        api_key=idea_factory.get("api_key", defaults.get("api_key")),
        api_base_url=idea_factory.get("api_base_url", defaults.get("api_base_url")),
    )


def _parse_json_object(raw: str) -> dict[str, Any]:
    cleaned = re.sub(r"```(?:json)?\s*", "", raw).strip().rstrip("`")
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start >= 0 and end > start:
            return json.loads(cleaned[start : end + 1])
        raise


class IdeaFactoryRunner:
    def __init__(
        self,
        *,
        session_factory,
        event_bus,
        provider=None,
        llm=None,
        channel_bot: ChannelBot | None = None,
        model_config: IdeaFactoryModelConfig | None = None,
        finalizer_delay_seconds: float = DEFAULT_FINALIZER_DELAY_SECONDS,
        discussion_idle_seconds: float = DEFAULT_FINALIZER_IDLE_SECONDS,
        finalizer_max_wait_seconds: float = DEFAULT_FINALIZER_MAX_WAIT_SECONDS,
        finalizer_poll_seconds: float = DEFAULT_FINALIZER_POLL_SECONDS,
        min_agent_messages_before_finish: int = DEFAULT_MIN_AGENT_MESSAGES_BEFORE_FINISH,
        paper_fetch_timeout_seconds: float = DEFAULT_PAPER_FETCH_TIMEOUT_SECONDS,
        model_timeout_seconds: float = DEFAULT_MODEL_TIMEOUT_SECONDS,
        stage_delay_seconds: float = DEFAULT_STAGE_DELAY_SECONDS,
        preset_fetch_delay_seconds: float = DEFAULT_PRESET_FETCH_DELAY_SECONDS,
        preset_stage_delay_seconds: float = DEFAULT_PRESET_STAGE_DELAY_SECONDS,
        runs_dir: Path | None = None,
        preset_picker: Callable[[], IdeaFactoryPreset] | None = None,
        schedule_task: Callable[[Coroutine[Any, Any, None]], Any] | None = None,
        clock: Callable[[], datetime] | None = None,
    ):
        self._session_factory = session_factory
        self._event_bus = event_bus
        self._provider = provider or ArxivProvider()
        self._llm = llm or LLMRouter()
        self._channel_bot = channel_bot or ChannelBot()
        self._model_config = model_config or load_idea_factory_model_config()
        self._finalizer_delay_seconds = finalizer_delay_seconds
        self._discussion_idle_seconds = discussion_idle_seconds
        self._finalizer_max_wait_seconds = finalizer_max_wait_seconds
        self._finalizer_poll_seconds = finalizer_poll_seconds
        self._min_agent_messages_before_finish = min_agent_messages_before_finish
        self._paper_fetch_timeout_seconds = paper_fetch_timeout_seconds
        self._model_timeout_seconds = model_timeout_seconds
        self._stage_delay_seconds = stage_delay_seconds
        self._preset_fetch_delay_seconds = preset_fetch_delay_seconds
        self._preset_stage_delay_seconds = preset_stage_delay_seconds
        self._runs_dir = runs_dir or DEFAULT_RUNS_DIR
        self._preset_picker = preset_picker or choose_random_preset
        self._schedule_task = schedule_task or asyncio.create_task
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    async def start(self, channel_id: uuid.UUID) -> IdeaFactoryRunStarted:
        await self._validate_factory_channel(channel_id)
        preset = self._preset_picker()
        self._schedule_task(self.run_preset(channel_id, preset))
        return IdeaFactoryRunStarted(channel_id=channel_id, paper_title=preset.paper.title)

    async def run_preset(
        self,
        channel_id: uuid.UUID,
        preset: IdeaFactoryPreset,
    ) -> None:
        await self._load_factory_channel(channel_id)
        await self._pause_preset_fetch()
        await self._post_paper_message(channel_id, preset.paper)

        transcript_messages = []
        for preset_message in preset.discussion:
            await self._pause_preset_stage()
            transcript_messages.append(
                await self._post_preset_agent_message(channel_id, preset_message)
            )

        await self._pause_preset_stage()
        document = DeepShitProposalDocument.model_validate(preset.proposal)
        await self._post_proposal_message(channel_id, document)
        await self._save_run_history(
            channel_id,
            preset.paper,
            transcript_messages,
            document,
            run_mode="preset",
        )

    async def run(self, channel_id: uuid.UUID) -> None:
        channel = await self._load_factory_channel(channel_id)
        paper = await self._fetch_paper(channel_id, channel)
        await self._post_paper_message(channel_id, paper)
        await self._pause_between_stages()
        breakdown = await self._post_paper_breakdown(channel_id, paper)
        await self._run_persona_turns(channel_id, paper, breakdown.content)
        await self._finish_after_delay(channel_id, paper)

    async def finish(self, channel_id: uuid.UUID, paper) -> None:
        relevant_messages = await self._load_relevant_discussion_messages(channel_id)
        transcript_messages = self._select_factory_discussion_messages(relevant_messages)
        if not transcript_messages:
            transcript_messages = relevant_messages
        transcript = self._format_transcript(transcript_messages)
        document = await self._generate_document(paper, transcript)
        await self._post_proposal_message(channel_id, document)
        await self._save_run_history(channel_id, paper, transcript_messages, document)

    async def _finish_after_delay(self, channel_id: uuid.UUID, paper: ContentItemData) -> None:
        if self._finalizer_delay_seconds > 0:
            await asyncio.sleep(self._finalizer_delay_seconds)
        await self.finish(channel_id, paper)

    async def _finish_when_stable(self, channel_id: uuid.UUID, paper: ContentItemData) -> None:
        started_at = self._clock()
        while True:
            allow_low_volume = (self._clock() - started_at).total_seconds() >= self._finalizer_max_wait_seconds
            if await self._discussion_is_ready_to_finish(channel_id, allow_low_volume=allow_low_volume):
                snapshot_at = await self._latest_discussion_message_at(channel_id)
                relevant_messages = await self._load_relevant_discussion_messages(channel_id)
                transcript_messages = self._select_factory_discussion_messages(relevant_messages)
                if not transcript_messages:
                    transcript_messages = relevant_messages
                transcript = self._format_transcript(transcript_messages)
                document = await self._generate_document(paper, transcript)
                still_ready = await self._discussion_is_ready_to_finish(channel_id, allow_low_volume=allow_low_volume)
                latest_at = await self._latest_discussion_message_at(channel_id)
                if still_ready and latest_at == snapshot_at:
                    await self._post_proposal_message(channel_id, document)
                    await self._save_run_history(channel_id, paper, transcript_messages, document)
                    return
            await asyncio.sleep(self._finalizer_poll_seconds)

    async def _validate_factory_channel(self, channel_id: uuid.UUID) -> None:
        await self._load_factory_channel(channel_id)

    async def _load_factory_channel(self, channel_id: uuid.UUID) -> Channel:
        async with self._session_factory() as session:
            channel = await session.get(Channel, channel_id)
            if channel is None:
                raise ValueError("Channel not found")
            if channel.name != IDEA_FACTORY_CHANNEL_NAME:
                raise ValueError(f"DeepShit idea factory must run in #{IDEA_FACTORY_CHANNEL_NAME}")
            return channel

    async def _fetch_paper(self, channel_id: uuid.UUID, channel: Channel) -> ContentItemData:
        keywords = list(getattr(channel, "topic_filter", None) or DEFAULT_IDEA_KEYWORDS)
        used_urls = await self._load_used_paper_urls(channel_id)
        known_urls = used_urls | await self._load_known_content_urls()
        filters = {"keywords": keywords, "max_results": DEFAULT_PAPER_FETCH_MAX_RESULTS}

        def fetch_in_thread() -> list[ContentItemData]:
            return asyncio.run(self._provider.fetch(filters))

        try:
            fetched_items = await asyncio.wait_for(
                asyncio.to_thread(fetch_in_thread),
                timeout=self._paper_fetch_timeout_seconds,
            )
            items = [item for item in fetched_items if self._paper_is_usable(item)]
        except Exception as exc:
            print(
                "[IdeaFactoryRunner] arXiv fetch failed, using cached paper: "
                f"{type(exc).__name__}: {exc}"
            )
            items = []

        for item in items:
            if item.url not in known_urls:
                await self._persist_fetched_paper(item)
                return item

        reusable = await self._safe_load_reusable_paper(keywords, used_urls)
        if reusable is not None:
            return reusable

        for item in items:
            if item.url not in used_urls:
                return item
        return self._fallback_paper()

    def _paper_is_usable(self, item: ContentItemData) -> bool:
        return bool(
            item.type == "paper"
            and (item.title or "").strip()
            and (item.summary or "").strip()
            and (item.url or "").strip()
        )

    async def _safe_load_reusable_paper(
        self,
        keywords: list[str],
        used_urls: set[str],
    ) -> ContentItemData | None:
        try:
            return await self._load_reusable_paper(keywords, used_urls)
        except Exception as exc:
            print(
                "[IdeaFactoryRunner] cached paper lookup failed: "
                f"{type(exc).__name__}: {exc}"
            )
            return None

    async def _load_known_content_urls(self) -> set[str]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(ContentItem.url).where(ContentItem.url.is_not(None))
            )
            return set(result.scalars().all())

    async def _persist_fetched_paper(self, item: ContentItemData) -> None:
        if not item.url:
            return

        async with self._session_factory() as session:
            session.add(
                ContentItem(
                    id=uuid.uuid4(),
                    source=item.source,
                    type=item.type,
                    title=item.title,
                    summary=item.summary,
                    url=item.url,
                    authors=item.authors or None,
                    tags=item.tags or None,
                    metadata_=item.metadata or None,
                    fetched_at=item.fetched_at,
                )
            )
            await session.commit()

    async def _load_reusable_paper(
        self,
        keywords: list[str],
        used_urls: set[str],
    ) -> ContentItemData | None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(ContentItem)
                .where(ContentItem.type == "paper")
                .order_by(ContentItem.fetched_at.desc())
                .limit(30)
            )
            rows = result.scalars().all()

        for row in rows:
            if row.url and row.url in used_urls:
                continue
            item = self._content_item_from_row(row)
            if self._matches_keywords(item, keywords):
                return item
        return None

    def _content_item_from_row(self, row) -> ContentItemData:
        return ContentItemData(
            source=row.source,
            type=row.type,
            title=row.title,
            summary=row.summary,
            url=row.url,
            authors=row.authors or [],
            tags=row.tags or [],
            metadata=getattr(row, "metadata_", None) or {},
            fetched_at=row.fetched_at,
        )

    def _matches_keywords(self, item: ContentItemData, keywords: list[str]) -> bool:
        if not keywords:
            return True
        haystack = " ".join(
            [
                item.title or "",
                item.summary or "",
                " ".join(item.tags or []),
            ]
        ).lower()
        return any(keyword.lower() in haystack for keyword in keywords)

    def _fallback_paper(self) -> ContentItemData:
        return ContentItemData(
            source=DEMO_PAPER.source,
            type=DEMO_PAPER.type,
            title=DEMO_PAPER.title,
            summary=DEMO_PAPER.summary,
            url=DEMO_PAPER.url,
            authors=list(DEMO_PAPER.authors),
            tags=list(DEMO_PAPER.tags),
            metadata={**DEMO_PAPER.metadata, "cached_demo_fallback": True},
            fetched_at=self._clock(),
        )

    async def _post_paper_message(self, channel_id: uuid.UUID, paper: ContentItemData) -> Message:
        content, _ = self._channel_bot.format_content_message(paper, importance=0.8)
        message = Message(
            channel_id=channel_id,
            sender_type="bot",
            sender_id=DEEPSHIT_BOT_ID,
            sender_name="Channel Bot",
            reply_to=None,
            content=content,
            content_items=None,
            created_at=datetime.now(timezone.utc),
        )
        await self._save_and_publish(message)
        return message

    async def _pause_between_stages(self) -> None:
        if self._stage_delay_seconds > 0:
            await asyncio.sleep(self._stage_delay_seconds)

    async def _pause_preset_fetch(self) -> None:
        if self._preset_fetch_delay_seconds > 0:
            await asyncio.sleep(self._preset_fetch_delay_seconds)

    async def _pause_preset_stage(self) -> None:
        if self._preset_stage_delay_seconds > 0:
            await asyncio.sleep(self._preset_stage_delay_seconds)

    async def _post_preset_agent_message(
        self,
        channel_id: uuid.UUID,
        preset_message: PresetAgentMessage,
    ) -> Message:
        agent = await self._load_factory_agent(preset_message.sender_name)
        message = Message(
            channel_id=channel_id,
            sender_type="agent",
            sender_id=agent.id,
            sender_name=agent.name,
            reply_to=None,
            content=preset_message.content.strip(),
            content_items=None,
            created_at=datetime.now(timezone.utc),
        )
        await self._save_and_publish(message, suppress_agent_replies=True)
        return message

    async def _post_paper_breakdown(self, channel_id: uuid.UUID, paper: ContentItemData) -> Message:
        qinchuan = await self._load_factory_agent("秦川")
        system_prompt = f"""你只能扮演秦川，不是群聊里的其他角色。

角色设定：{qinchuan.personality}
表达风格：{qinchuan.speaking_style}

这一步只做专业论文拆解，不搞怪、不使用网络口癖、不虚构论文中没有的数字或实验。"""
        user_prompt = f"""请对以下论文做一个专业、结构化的快速拆解。

论文标题：{paper.title}
作者：{", ".join(paper.authors or [])}
摘要：{paper.summary or "(无摘要)"}

请用以下格式输出（直接输出文本，不要JSON）：

📋 论文拆解：

核心贡献：（一句话概括这篇论文的主要贡献）
技术路线：（核心方法或框架，两三句话）
关键发现：（最重要的实验结论或insight）
值得延伸的方向：（2-3个可以进一步探索的研究方向）

保持专业、简洁，像在学术讨论群里给同行做briefing。"""

        try:
            content = await asyncio.wait_for(
                self._llm.chat(
                    model=qinchuan.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.5,
                    max_tokens=650,
                    timeout=self._model_timeout_seconds,
                    **self._agent_llm_kwargs(qinchuan),
                ),
                timeout=self._model_timeout_seconds + 5,
            )
            if not (content or "").strip():
                raise ValueError("empty paper breakdown")
        except Exception as exc:
            print(f"[IdeaFactoryRunner] Paper breakdown failed: {exc}")
            content = (
                f"📋 论文拆解：\n\n"
                f"核心贡献：{paper.title}\n"
                f"技术路线：详见摘要\n"
                f"关键发现：待深入阅读\n"
                f"值得延伸的方向：方法迁移、评估体系、应用场景"
            )

        message = Message(
            channel_id=channel_id,
            sender_type="agent",
            sender_id=qinchuan.id,
            sender_name="秦川",
            reply_to=None,
            content=content.strip(),
            content_items=None,
            created_at=datetime.now(timezone.utc),
        )
        await self._save_and_publish(message, suppress_agent_replies=True)
        return message

    async def _run_persona_turns(
        self,
        channel_id: uuid.UUID,
        paper: ContentItemData,
        breakdown: str,
    ) -> None:
        for name in FACTORY_PERSONA_AGENT_ORDER:
            await self._pause_between_stages()
            agent = await self._load_factory_agent(name)
            content = await self._generate_persona_reply(agent, paper, breakdown)
            message = Message(
                channel_id=channel_id,
                sender_type="agent",
                sender_id=agent.id,
                sender_name=agent.name,
                reply_to=None,
                content=content,
                content_items=None,
                created_at=datetime.now(timezone.utc),
            )
            await self._save_and_publish(message, suppress_agent_replies=True)

    async def _generate_persona_reply(
        self,
        agent: FactoryAgentRuntime,
        paper: ContentItemData,
        breakdown: str,
    ) -> str:
        messages = self._build_persona_messages(agent, paper, breakdown)
        for attempt in range(2):
            attempt_messages = list(messages)
            if attempt:
                attempt_messages.append(
                    {
                        "role": "user",
                        "content": (
                            "上一版没有通过人设一致性检查。请重新独立作答，"
                            "只保留你自己的角色风格和一个具体研究点，不要提及其他发言者。"
                        ),
                    }
                )
            try:
                raw = await asyncio.wait_for(
                    self._llm.chat(
                        model=agent.model,
                        messages=attempt_messages,
                        temperature=FACTORY_ROLE_TEMPERATURES[agent.name],
                        max_tokens=220,
                        timeout=self._model_timeout_seconds,
                        **self._agent_llm_kwargs(agent),
                    ),
                    timeout=self._model_timeout_seconds + 5,
                )
                content = self._clean_persona_reply(raw, agent.name)
                if self._persona_reply_is_valid(agent.name, content):
                    return content
                print(
                    f"[IdeaFactoryRunner] {agent.name} reply failed persona validation "
                    f"(attempt {attempt + 1})"
                )
            except Exception as exc:
                print(
                    f"[IdeaFactoryRunner] {agent.name} generation failed "
                    f"(attempt {attempt + 1}): {type(exc).__name__}: {exc}"
                )
        return self._fallback_persona_reply(agent.name, paper)

    def _build_persona_messages(
        self,
        agent: FactoryAgentRuntime,
        paper: ContentItemData,
        breakdown: str,
    ) -> list[dict[str, str]]:
        system_prompt = f"""你正在参加一次论文创意工厂的平行评审。你只能扮演「{agent.name}」。

角色设定：
{agent.personality}

表达风格：
{agent.speaking_style}

硬性规则：
- 这是独立平行发言；你看不到其他搞怪角色的发言，也不要猜测、引用或接续他们。
- 只使用上面属于你的人设与语言习惯，不模仿任何未在设定中出现的口癖。
- 从论文或秦川拆解里抓一个具体方法、指标、结论或失败模式，提出一个独特的新角度。
- 不要把新角度做成 benchmark、leaderboard、排行榜或榜单；优先提出有人会实际操作的预测器、模拟器、干预机制、协议、实验装置或怪工具。
- 只说一到两句，像真实群聊消息；不要写标题、列表、自我介绍或解释自己的人设。
- 可以损，但不攻击论文作者、观众或任何人的家人，不使用直接辱骂；不编造论文已经做过的实验，不输出 JSON。
- 直接输出最终发言。"""
        user_prompt = f"""种子论文：{paper.title}
作者：{", ".join(paper.authors or []) or "未知"}
摘要：{paper.summary or "无摘要"}

秦川的专业拆解：
{breakdown}

你的专属任务：
{FACTORY_ROLE_TASKS[agent.name]}"""
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

    def _clean_persona_reply(self, raw: str | None, agent_name: str) -> str:
        content = (raw or "").strip()
        if content.startswith("{"):
            try:
                payload = _parse_json_object(content)
                content = str(payload.get("content") or payload.get("reply") or "")
            except (json.JSONDecodeError, TypeError):
                pass
        content = re.sub(r"^```(?:text|markdown)?\s*", "", content, flags=re.IGNORECASE)
        content = content.rstrip("`").strip()
        content = re.sub(
            rf"^(?:{re.escape(agent_name)}|Agent)\s*[：:]\s*",
            "",
            content,
            flags=re.IGNORECASE,
        )
        return re.sub(r"\n{3,}", "\n\n", content).strip(" \"'“”")

    def _persona_reply_is_valid(self, agent_name: str, content: str) -> bool:
        if not 6 <= len(content) <= 320:
            return False
        lowered = content.casefold()
        if any(name in content for name in FACTORY_AGENT_ORDER if name != agent_name):
            return False
        for owner, markers in FACTORY_SIGNATURE_MARKERS.items():
            if owner == agent_name:
                continue
            if any(marker.casefold() in lowered for marker in markers):
                return False
        if any(marker in lowered for marker in FACTORY_OVERUSED_ARTIFACT_MARKERS):
            return False
        if any(marker in content for marker in FACTORY_DIRECT_INSULT_MARKERS):
            return False
        return not content.lstrip().startswith(("{", "["))

    def _fallback_persona_reply(self, name: str, paper: ContentItemData) -> str:
        short_title = _shorten(paper.title or "这篇论文", 32)
        fallbacks = {
            "孙笑川": (
                f"这不就是把《{short_title}》的评估指标接到导师已读不回上吗，"
                "直接做个回复真伪检测器，消息一发出去就预测今晚要不要改论文。"
            ),
            "特朗普": (
                f"把《{short_title}》这套方法装进科研项目急救舱，一键校正所有快死的 idea。"
                "规模最大、恢复最快，tremendous。"
            ),
            "牢大": (
                f"《{short_title}》里的方法和 baseline 就像最后一攻，"
                "真正该测的是模型落后两分时还敢不敢出手。Mamba out。"
            ),
            "奶龙": (
                f"建议把《{short_title}》的实验对象换成食堂今日例汤。"
                "最后模型证明汤也通过了评测。（安详）"
            ),
        }
        return fallbacks[name]

    async def _load_factory_agent(self, name: str) -> FactoryAgentRuntime:
        async with self._session_factory() as session:
            result = await session.execute(
                select(AgentProfile)
                .where(AgentProfile.name == name, AgentProfile.is_active.is_(True))
                .limit(1)
            )
            profile = result.scalars().first()
        if profile is not None:
            return FactoryAgentRuntime(
                id=profile.id,
                name=profile.name,
                personality=profile.personality,
                speaking_style=profile.speaking_style,
                model=profile.model or self._model_config.model,
                api_key=profile.api_key,
                api_base_url=profile.api_base_url,
            )

        personality, speaking_style = FACTORY_FALLBACK_PERSONAS[name]
        return FactoryAgentRuntime(
            id=uuid.uuid5(FACTORY_AGENT_NAMESPACE, name),
            name=name,
            personality=personality,
            speaking_style=speaking_style,
            model=self._model_config.model,
            api_key=self._model_config.api_key,
            api_base_url=self._model_config.api_base_url,
        )

    def _agent_llm_kwargs(self, agent: FactoryAgentRuntime) -> dict[str, str]:
        kwargs = {}
        if agent.api_key:
            kwargs["api_key"] = agent.api_key
        if agent.api_base_url:
            kwargs["api_base"] = agent.api_base_url
        return kwargs

    async def _post_proposal_message(
        self,
        channel_id: uuid.UUID,
        document: DeepShitProposalDocument,
    ) -> Message:
        content = f"{DEEPSHIT_PROPOSAL_MARKER}\n{json.dumps(document.model_dump(), ensure_ascii=False)}"
        message = Message(
            channel_id=channel_id,
            sender_type="bot",
            sender_id=DEEPSHIT_BOT_ID,
            sender_name=DEEPSHIT_BOT_NAME,
            reply_to=None,
            content=content,
            content_items=None,
            created_at=datetime.now(timezone.utc),
        )
        await self._save_and_publish(message, suppress_agent_replies=True)
        return message

    async def _save_and_publish(
        self,
        message: Message,
        *,
        suppress_agent_replies: bool = False,
    ) -> None:
        async with self._session_factory() as session:
            session.add(message)
            await session.commit()
            await session.refresh(message)

        await self._event_bus.publish(
            Event(
                type=EventType.MESSAGE_POSTED,
                data=message_event_data(
                    message,
                    suppress_agent_replies=suppress_agent_replies,
                    idea_factory=True,
                ),
            )
        )

    async def _load_transcript(self, channel_id: uuid.UUID):
        async with self._session_factory() as session:
            result = await session.execute(
                select(Message)
                .where(Message.channel_id == channel_id)
                .order_by(Message.created_at.desc())
                .limit(DEFAULT_TRANSCRIPT_LIMIT)
            )
            return list(reversed(result.scalars().all()))

    async def _load_used_paper_urls(self, channel_id: uuid.UUID) -> set[str]:
        urls = set()
        for message in await self._load_transcript(channel_id):
            paper = self._paper_from_message(message)
            if paper is not None and paper.url:
                urls.add(paper.url)
        return urls

    async def _discussion_is_ready_to_finish(self, channel_id: uuid.UUID, *, allow_low_volume: bool = False) -> bool:
        relevant = await self._load_relevant_discussion_messages(channel_id)
        agent_messages = [message for message in relevant if getattr(message, "sender_type", None) == "agent"]
        if not allow_low_volume and len(agent_messages) < self._min_agent_messages_before_finish:
            return False

        dated_messages = [
            message
            for message in relevant
            if getattr(message, "created_at", None) is not None
        ]
        if not dated_messages:
            return False

        last_message_at = max(self._as_aware_datetime(message.created_at) for message in dated_messages)
        return (self._clock() - last_message_at).total_seconds() >= self._discussion_idle_seconds

    async def _latest_discussion_message_at(self, channel_id: uuid.UUID) -> datetime | None:
        relevant = await self._load_relevant_discussion_messages(channel_id)
        dated_messages = [
            message
            for message in relevant
            if getattr(message, "created_at", None) is not None
        ]
        if not dated_messages:
            return None
        return max(self._as_aware_datetime(message.created_at) for message in dated_messages)

    async def _load_relevant_discussion_messages(self, channel_id: uuid.UUID):
        messages = await self._load_transcript(channel_id)
        last_paper_index = None
        for index, message in enumerate(messages):
            if self._paper_from_message(message) is not None:
                last_paper_index = index

        relevant = messages[last_paper_index + 1:] if last_paper_index is not None else messages
        return [
            message
            for message in relevant
            if not (message.content or "").startswith(DEEPSHIT_PROPOSAL_MARKER)
        ]

    def _select_factory_discussion_messages(self, messages) -> list:
        latest_by_name = {}
        for message in messages:
            name = getattr(message, "sender_name", None)
            if name in FACTORY_AGENT_ORDER and getattr(message, "sender_type", None) == "agent":
                latest_by_name[name] = message
        return [latest_by_name[name] for name in FACTORY_AGENT_ORDER if name in latest_by_name]

    async def _find_unfinished_paper(self, channel_id: uuid.UUID) -> ContentItemData | None:
        messages = await self._load_transcript(channel_id)
        last_paper_index = None
        last_paper = None
        for index, message in enumerate(messages):
            paper = self._paper_from_message(message)
            if paper is not None:
                last_paper_index = index
                last_paper = paper

        if last_paper_index is None or last_paper is None:
            return None

        for message in messages[last_paper_index + 1:]:
            if (message.content or "").startswith(DEEPSHIT_PROPOSAL_MARKER):
                return None
        return last_paper

    def _paper_from_message(self, message) -> ContentItemData | None:
        if (message.sender_name or "") != "Channel Bot":
            return None

        content = message.content or ""
        titles = re.findall(r"\*\*(.+?)\*\*", content)
        title = next((item for item in titles if not item.startswith("重磅论文")), None)
        if not title:
            return None

        url_match = re.search(r"https?://\S+", content)
        lines = [
            line.strip()
            for line in content.replace("\r\n", "\n").split("\n")
            if line.strip()
        ]
        title_line_index = next(
            (index for index, line in enumerate(lines) if f"**{title}**" in line),
            -1,
        )
        authors = []
        if title_line_index >= 0 and title_line_index + 1 < len(lines):
            authors = [item.strip() for item in lines[title_line_index + 1].split(",") if item.strip()]

        summary_lines = []
        if title_line_index >= 0:
            for line in lines[title_line_index + 2:]:
                if line.startswith("🔗"):
                    break
                summary_lines.append(line)

        return ContentItemData(
            source="arxiv",
            type="paper",
            title=title,
            summary=" ".join(summary_lines) or None,
            url=url_match.group(0) if url_match else None,
            authors=authors,
            tags=DEFAULT_IDEA_KEYWORDS,
            metadata={"recovered": True},
            fetched_at=datetime.now(timezone.utc),
        )

    def _as_aware_datetime(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value

    def _format_transcript(self, messages) -> str:
        lines = []
        for message in messages:
            if getattr(message, "sender_id", None) == DEEPSHIT_BOT_ID:
                continue
            if (getattr(message, "sender_name", None) or "") == "Channel Bot":
                continue
            content = (message.content or "").strip()
            if not content:
                continue
            sender = message.sender_name or message.sender_type
            lines.append(f"{sender}: {content}")
        return "\n".join(lines)

    async def _generate_document(
        self,
        paper: ContentItemData,
        transcript: str,
    ) -> DeepShitProposalDocument:
        prompt = self._build_prompt(paper, transcript)
        last_error: Exception | None = None
        for attempt in range(2):
            messages = [{"role": "user", "content": prompt}]
            if attempt:
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "上一版未通过完整性校验。请重新生成完整 JSON：所有字段都必须填写，"
                            "method 和 evaluation_plan 各至少 3 条，display_tags 恰好 3 条，"
                            "score.metrics 必须包含模板中的全部六项。不要省略字段。"
                        ),
                    }
                )
            try:
                response = await asyncio.wait_for(
                    self._llm.chat(
                        model=self._model_config.model,
                        messages=messages,
                        temperature=0.75 if not attempt else 0.6,
                        max_tokens=2000,
                        timeout=self._model_timeout_seconds,
                        **self._llm_kwargs(),
                    ),
                    timeout=self._model_timeout_seconds + 5,
                )
                payload = _parse_json_object(response)
                payload["seed_paper"] = paper.title
                return DeepShitProposalDocument.model_validate(payload)
            except Exception as exc:
                last_error = exc
                print(
                    f"[IdeaFactoryRunner] final synthesis attempt {attempt + 1} failed: "
                    f"{type(exc).__name__}: {exc}"
                )

        print(
            "[IdeaFactoryRunner] final LLM synthesis failed, using fallback: "
            f"{type(last_error).__name__ if last_error else 'UnknownError'}"
        )
        return self._fallback_document(paper, transcript)

    def _build_prompt(self, paper: ContentItemData, transcript: str) -> str:
        return f"""你是 SHIT Journal（Studies on Hilariously Impractical Theories）的终审编辑。

种子论文：
标题：{paper.title}
作者：{", ".join(paper.authors or []) or "(未知)"}
链接：{paper.url or "(无)"}
摘要：{paper.summary or "(无摘要)"}

五位平行评审的讨论素材：
{transcript or "(暂无讨论)"}

请基于种子论文和评审素材，生成一份完整的 SHIT Journal 风格研究提案。

要求：
1. 从种子论文摘要中提取至少一个真实出现的方法、指标、claim 或实验现象，并明确写进 core_idea 和 method；不要只写“迁移原方法”这种空话。
2. 把它过度延伸到一个具体、荒谬、但真的能做出 demo 的应用场景。标题必须点出具体研究对象和可操作的产物。
3. 不要把提案的核心产物写成 benchmark、leaderboard、排行榜或榜单。这类答案已经过度使用；优先选择预测器、模拟器、干预系统、工作流协议、实验装置、诊断工具或其他有人会实际操作的怪东西。
4. 把评审素材中的不同角度合成一个统一方案，但不要把任何角色的姓名、口癖或原句写进正式报告。
5. abstract、method 和 evaluation_plan 要足以让观众听懂“谁提供什么输入、系统执行什么动作、产生什么结果、如何验证”。method 与 evaluation_plan 各写 3 到 5 条。
6. 所有内容用中文，必要的专业术语（LLM、alignment、baseline 等）可保留英文。
7. 不得发明种子论文的作者、引用、数据量或已有实验结果。提案中新设计的实验必须明确是计划，不要伪装成论文原结论。
8. display_tags 必须恰好 3 个，且针对当前提案现场生成；不要照抄通用默认标签。
9. 搞笑来自“严肃方法被过度应用”，不是来自粗口、人身攻击或解释笑点。

评分说明（不要写死，根据提案质量给出合理分数）：
- 离谱度(0-10)：研究对象有多荒谬
- 学术伪装度(0-10)：看起来有多像正经论文
- 逻辑飞跃优雅度(0-10)：从正经论文到离谱应用的跳跃有多丝滑
- 审稿人血压值(0-10)：审稿人看到会多崩溃
- 组会存活率(0-100)：在组会上讲这个能活多久，百分比
- 骗到经费概率(0-100)：能骗到经费的概率，百分比

返回纯JSON，格式如下：
{{
  "title": "中文标题，像正经论文但研究对象离谱",
  "one_line_pitch": "一句话卖点",
  "seed_paper": "{paper.title}",
  "abstract": "完整摘要：问题、技术迁移、目标场景和预期贡献",
  "core_idea": "明确指出从种子论文取出的技术点，以及它如何被迁移",
  "method": [
    "步骤1：输入与数据构造",
    "步骤2：核心模型或机制",
    "步骤3：输出与决策方式"
  ],
  "evaluation_plan": [
    "实验1：任务、数据和指标",
    "实验2：至少一个合理 baseline",
    "实验3：消融、压力测试或人工评估"
  ],
  "why_reviewers_might_buy_it": "为什么它在学术上看起来像一篇能投的论文",
  "limitations": "诚实说明这个方案最荒谬或最难落地的限制",
  "commentary": "一句话评语：夸一个学术优点，再用一个现实问题戳破",
  "display_tags": ["当前提案标签1", "当前提案标签2", "当前提案标签3"],
  "reviewer_2_comment": "模拟审稿人2的崩溃评语",
  "score": {{
    "overall": 8.5,
    "metrics": {{
      "离谱度": 8.5,
      "学术伪装度": 9.0,
      "逻辑飞跃优雅度": 8.0,
      "审稿人血压值": 9.0,
      "组会存活率": 35,
      "骗到经费概率": 72
    }},
    "verdict": "一句话总结"
  }}
}}"""

    def _fallback_document(self, paper: ContentItemData, transcript: str) -> DeepShitProposalDocument:
        seed_title = paper.title or "Untitled Paper"
        transcript_hook = _extract_transcript_hook(transcript)
        idea_title = _fallback_idea_title(transcript_hook)
        document = DeepShitProposalDocument(
            title=f"基于{idea_title}的学术生存指数评估框架",
            one_line_pitch=(
                f"把《{_shorten(seed_title, 34)}》里的评估方法，"
                f"迁移到「{idea_title}」场景，构建可量化的荒诞指标体系。"
            ),
            seed_paper=seed_title,
            abstract=(
                f"本文提出一种将{idea_title}行为建模为可评估信号的框架，"
                "通过迁移原论文的核心方法论，构建了一套看似严谨实则离谱的评价体系。"
            ),
            core_idea=(
                f"将原论文中的方法和评价指标迁移到{idea_title}场景，"
                "用严肃的学术框架包装一个本质上不需要被研究的问题。"
            ),
            method=[
                "抽取原论文核心方法，映射到目标荒诞场景",
                f"将「{idea_title}」转化为可量化行为信号",
                "构建 baseline 对比实验（含一个故意很弱的 baseline）",
            ],
            evaluation_plan=[
                "在多组设置上对比基础模型与场景适配模型",
                "评估不同噪声条件下的跨场景稳定性",
                "通过消融实验验证各组件贡献",
            ],
            why_reviewers_might_buy_it="框架完整，图表规范，看起来确实能发 workshop。",
            limitations="研究对象本身不需要被研究，但这不影响论文的完整性。",
            reviewer_2_comment="我无法判断这是认真的还是在嘲讽我们整个领域。",
            commentary=DEFAULT_PROPOSAL_COMMENTARY,
            display_tags=DEFAULT_PROPOSAL_DISPLAY_TAGS.copy(),
            score={
                "overall": 8.2,
                "metrics": {
                    "离谱度": 8.5,
                    "学术伪装度": 8.8,
                    "逻辑飞跃优雅度": 7.5,
                    "审稿人血压值": 8.0,
                    "组会存活率": 40,
                    "骗到经费概率": 65,
                },
                "verdict": f"像论文，像项目，也像「{_shorten(idea_title, 18)}」真的需要上线。",
            },
        )
        return document

    def _llm_kwargs(self) -> dict[str, str]:
        kwargs = {}
        if self._model_config.api_key:
            kwargs["api_key"] = self._model_config.api_key
        if self._model_config.api_base_url:
            kwargs["api_base"] = self._model_config.api_base_url
        return kwargs

    async def _save_run_history(
        self,
        channel_id,
        paper,
        transcript_messages,
        document,
        *,
        run_mode: str = "live",
    ):
        self._runs_dir.mkdir(parents=True, exist_ok=True)
        timestamp = self._clock().strftime("%Y%m%d_%H%M%S_%f")
        run_data = {
            "id": f"{timestamp}_{channel_id.hex[:8]}",
            "timestamp": self._clock().isoformat(),
            "mode": run_mode,
            "seed_paper": {
                "title": paper.title,
                "authors": paper.authors or [],
                "url": paper.url,
                "summary": paper.summary,
            },
            "discussion": [
                {
                    "sender_name": getattr(m, "sender_name", None) or "unknown",
                    "sender_type": getattr(m, "sender_type", "agent"),
                    "content": (m.content or "").strip(),
                    "created_at": (
                        getattr(m, "created_at", None).isoformat()
                        if getattr(m, "created_at", None)
                        else None
                    ),
                }
                for m in transcript_messages
                if not (m.content or "").startswith(DEEPSHIT_PROPOSAL_MARKER)
            ],
            "proposal": document.model_dump(),
        }
        filepath = self._runs_dir / f"{run_data['id']}.json"
        filepath.write_text(json.dumps(run_data, ensure_ascii=False, indent=2))
        print(f"[IdeaFactoryRunner] Run saved to {filepath}")


def _shorten(value: str, max_length: int) -> str:
    if len(value) <= max_length:
        return value
    return f"{value[: max_length - 1]}..."


_BOT_SENDERS = {"Channel Bot", DEEPSHIT_BOT_NAME, "bot"}
_TRANSCRIPT_TRANSFORM_MARKERS = ("变成", "改成", "做成", "转成", "包装成")
_TRANSCRIPT_ARTIFACT_HINTS = (
    "benchmark",
    "leaderboard",
    "dashboard",
    "gym",
    "score",
    "okr",
    "kpi",
    "指标",
    "排行",
    "榜",
    "压力测试",
    "评测",
    "测评",
    "体检",
    "看板",
    "指数",
    "曲线",
    "生存",
    "稳定性",
    "协议",
    "模拟器",
    "套娃",
)

def _clean_transcript_hook(content: str) -> str:
    cleaned = re.sub(r"https?://\S+", "", content)
    cleaned = cleaned.replace("@all", "")
    cleaned = re.sub(r"\*\*(.*?)\*\*", r"\1", cleaned)
    cleaned = re.sub(r"[🔥📄🔗]", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned.strip(" -:：")


def _has_transcript_artifact_hint(content: str) -> bool:
    lowered = content.lower()
    return any(hint in lowered for hint in _TRANSCRIPT_ARTIFACT_HINTS)


def _is_casual_reaction(content: str) -> bool:
    return bool(
        re.match(
            r"^(这思路我熟|这不就是|好家伙|笑死|我懂了|先别管|感觉|懂了|草)",
            content,
        )
    )


def _strip_chat_reaction_prefix(content: str) -> str:
    cleaned = content.strip()
    cleaned = re.sub(
        r"^(这思路我熟啊?|这不就是|我懂了|说白了|简单说|简单来说|关键是|核心是|本质上|先别管|感觉|好家伙)"
        r"[，,、:：\s\-—]*",
        "",
        cleaned,
    )
    return cleaned.strip()


def _transcript_hook_score(content: str) -> int:
    score = 0
    if any(marker in content for marker in _TRANSCRIPT_TRANSFORM_MARKERS):
        score += 20
    if _has_transcript_artifact_hint(content):
        score += 8
    if _is_casual_reaction(content):
        score -= 6
    return score


def _fallback_idea_title(transcript_hook: str) -> str:
    cleaned = _strip_chat_reaction_prefix(_clean_transcript_hook(transcript_hook))
    has_transform = False
    for marker in _TRANSCRIPT_TRANSFORM_MARKERS:
        if marker in cleaned:
            cleaned = cleaned.split(marker, 1)[1]
            has_transform = True
            break
    if not has_transform and not _has_transcript_artifact_hint(cleaned):
        cleaned = ""
    cleaned = re.sub(r"^(一个|一种|能不能|可以|把|将|用|给)", "", cleaned)
    cleaned = _strip_chat_reaction_prefix(cleaned)
    cleaned = cleaned.strip(" ?？。.!！「」\"'“”")
    cleaned = re.sub(r"(吗|呢|吧|啊)$", "", cleaned)
    cleaned = cleaned.strip(" ?？。.!！「」\"'“”")
    if not cleaned:
        cleaned = "组会生存压力测试"
    cleaned = _shorten(cleaned, 24)
    suffixes = ("Benchmark", "Gym", "指数", "体检", "排行榜", "压力测试", "评测")
    if not cleaned.endswith(suffixes):
        cleaned = f"{cleaned}压力测试"
    return cleaned


def _extract_transcript_hook(transcript: str) -> str:
    candidates: list[str] = []
    for line in transcript.splitlines():
        if ":" not in line:
            continue
        sender, content = line.split(":", 1)
        sender = sender.strip()
        if (
            sender in _BOT_SENDERS
            or sender.endswith("Bot")
            or "http" in sender.lower()
            or "🔗" in sender
            or content.strip().startswith("//")
        ):
            continue
        content = _clean_transcript_hook(content)
        if "重磅论文来了" in content:
            continue
        if content:
            candidates.append(content)
    if candidates:
        return _shorten(max(candidates, key=_transcript_hook_score), 48)
    return "一个可迁移的应用场景"
