import asyncio
import json
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Coroutine

from pydantic import AliasChoices, BaseModel, Field
from sqlalchemy import select

from app.agents.channel_bot import ChannelBot
from app.events.payloads import message_event_data
from app.events.types import Event, EventType
from app.llm.router import LLMRouter
from app.models.channel import Channel
from app.models.content_item import ContentItem
from app.models.message import Message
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
DEFAULT_MIN_AGENT_MESSAGES_BEFORE_FINISH = 8
DEFAULT_TRANSCRIPT_LIMIT = 40
DEFAULT_PAPER_FETCH_TIMEOUT_SECONDS = 8
DEFAULT_MODEL_TIMEOUT_SECONDS = 35
DEFAULT_PAPER_FETCH_MAX_RESULTS = 20
DEFAULT_MODEL = "openai/deepseek-v4-flash"
DEFAULT_PROPOSAL_COMMENTARY = (
    "这个题目的优点是图一画老师会点头，"
    "缺点是第二天就要找人标数据。"
)
DEFAULT_PROPOSAL_DISPLAY_TAGS = ["可画雷达图", "可撑过组会前五分钟", "需要三位实习生标注"]


class DeepShitProposalDocument(BaseModel):
    title: str
    one_line_pitch: str
    seed_paper: str
    abstract: str = ""
    core_idea: str = ""
    method: list[str] = Field(default_factory=list)
    evaluation_plan: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("evaluation_plan", "fake_experiments"),
    )
    why_reviewers_might_buy_it: str = ""
    limitations: str = Field(
        default="",
        validation_alias=AliasChoices("limitations", "why_it_is_deepshit"),
    )
    reviewer_2_comment: str
    score: dict
    commentary: str = DEFAULT_PROPOSAL_COMMENTARY
    display_tags: list[str] = Field(
        default_factory=lambda: DEFAULT_PROPOSAL_DISPLAY_TAGS.copy()
    )


class IdeaFactoryRunStarted(BaseModel):
    channel_id: uuid.UUID
    paper_title: str


@dataclass(frozen=True)
class IdeaFactoryModelConfig:
    model: str = DEFAULT_MODEL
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
        self._schedule_task = schedule_task or asyncio.create_task
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    async def start(self, channel_id: uuid.UUID) -> IdeaFactoryRunStarted:
        await self._validate_factory_channel(channel_id)
        unfinished_paper = await self._find_unfinished_paper(channel_id)
        if unfinished_paper is not None:
            self._schedule_task(self._finish_when_stable(channel_id, unfinished_paper))
            return IdeaFactoryRunStarted(channel_id=channel_id, paper_title="pending")

        self._schedule_task(self.run(channel_id))
        return IdeaFactoryRunStarted(channel_id=channel_id, paper_title="pending")

    async def run(self, channel_id: uuid.UUID) -> None:
        channel = await self._load_factory_channel(channel_id)
        paper = await self._fetch_paper(channel_id, channel)
        await self._post_paper_message(channel_id, paper)
        self._schedule_task(self._finish_after_delay(channel_id, paper))

    async def finish(self, channel_id: uuid.UUID, paper) -> None:
        transcript_messages = await self._load_transcript(channel_id)
        transcript = self._format_transcript(transcript_messages)
        document = await self._generate_document(paper, transcript)
        await self._post_proposal_message(channel_id, document)

    async def _finish_after_delay(self, channel_id: uuid.UUID, paper: ContentItemData) -> None:
        if self._finalizer_delay_seconds > 0:
            await asyncio.sleep(self._finalizer_delay_seconds)
        await self._finish_when_stable(channel_id, paper)

    async def _finish_when_stable(self, channel_id: uuid.UUID, paper: ContentItemData) -> None:
        started_at = self._clock()
        while True:
            allow_low_volume = (self._clock() - started_at).total_seconds() >= self._finalizer_max_wait_seconds
            if await self._discussion_is_ready_to_finish(channel_id, allow_low_volume=allow_low_volume):
                snapshot_at = await self._latest_discussion_message_at(channel_id)
                transcript_messages = await self._load_transcript(channel_id)
                transcript = self._format_transcript(transcript_messages)
                document = await self._generate_document(paper, transcript)
                still_ready = await self._discussion_is_ready_to_finish(channel_id, allow_low_volume=allow_low_volume)
                latest_at = await self._latest_discussion_message_at(channel_id)
                if still_ready and latest_at == snapshot_at:
                    await self._post_proposal_message(channel_id, document)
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
            items = await asyncio.wait_for(
                asyncio.to_thread(fetch_in_thread),
                timeout=self._paper_fetch_timeout_seconds,
            )
        except Exception:
            return await self._load_reusable_paper(keywords, used_urls) or self._fallback_paper()

        for item in items:
            if not item.url or item.url not in known_urls:
                await self._persist_fetched_paper(item)
                return item
        return await self._load_reusable_paper(keywords, used_urls) or (items[0] if items else self._fallback_paper())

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
            source="fallback",
            type="paper",
            title="LLM Agents 能撑过王司徒吗？",
            summary=(
                "A demo fallback paper used when arXiv is slow. It asks whether multi-agent "
                "systems can preserve useful reasoning when exposed to adversarial review, "
                "ambiguous evaluation criteria, and social pressure."
            ),
            url="https://arxiv.org/",
            authors=["DeepShit Demo"],
            tags=["LLM", "multi-agent", "evaluation"],
            metadata={"fallback": True},
            fetched_at=datetime.now(timezone.utc),
        )

    async def _post_paper_message(self, channel_id: uuid.UUID, paper: ContentItemData) -> Message:
        content, _ = self._channel_bot.format_content_message(paper, importance=0.8)
        message = Message(
            channel_id=channel_id,
            sender_type="bot",
            sender_id=uuid.UUID("00000000-0000-0000-0000-000000000001"),
            sender_name="Channel Bot",
            reply_to=None,
            content=content,
            content_items=None,
            created_at=datetime.now(timezone.utc),
        )
        await self._save_and_publish(message)
        return message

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
        await self._save_and_publish(message)
        return message

    async def _save_and_publish(self, message: Message) -> None:
        async with self._session_factory() as session:
            session.add(message)
            await session.commit()
            await session.refresh(message)

        await self._event_bus.publish(
            Event(type=EventType.MESSAGE_POSTED, data=message_event_data(message))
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
        try:
            response = await asyncio.wait_for(
                self._llm.chat(
                    model=self._model_config.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.9,
                    max_tokens=700,
                    timeout=self._model_timeout_seconds,
                    **self._llm_kwargs(),
                ),
                timeout=self._model_timeout_seconds + 5,
            )
            document = DeepShitProposalDocument.model_validate(_parse_json_object(response))
            return document
        except Exception as exc:
            print(
                "[IdeaFactoryRunner] final LLM synthesis failed, using fallback: "
                f"{type(exc).__name__}: {exc}"
            )
            return self._fallback_document(paper, transcript)

    def _build_prompt(self, paper: ContentItemData, transcript: str) -> str:
        return f"""You are the final synthesis bot for a research-demo product.

Seed paper:
Title: {paper.title}
Authors: {", ".join(paper.authors or []) or "(unknown)"}
URL: {paper.url or "(none)"}
Abstract:
{paper.summary or "(no abstract)"}

Raw idea material from the channel:
{transcript or "(no agent discussion yet)"}

Create one half-serious, half-unhinged research proposal card. It must be visibly derived from the seed paper and the raw idea material. It should be paper-shaped, but keep visible weirdness in the artifact, title, score, and reviewer comment.

The output must be a concrete overextended research idea, not a generic framework. Turn one method, metric, task, or claim from the seed paper into a concrete mechanism that could be demoed, such as an OKR dashboard, group-meeting survival index, dating benchmark, cafeteria queue judge, reviewer-defense simulator, weekly-report alignment check, advisor-message risk score, smoke-density hallucination meter, or similarly specific artifact. The title must name the artifact, benchmark, task, product, or measurement target.

It should be funny because the mechanism and metrics are over-extended, not because the text explains the joke. Prefer oddly practical details: who clicks what, what score moves, what baseline embarrasses the system, what chart would appear in a talk.

The title, one_line_pitch, commentary, and reviewer_2_comment must be Chinese. Keep unavoidable paper terms such as LLM, alignment, benchmark, OKR, and dashboard as-is when useful.

The commentary should be one sharp Chinese sentence: praise one paper-shaped strength and undercut it with one practical inconvenience, without explaining why it is funny.

The display_tags must be generated from this specific idea. Write exactly 3 short Chinese tags that are funny demo labels, not generic defaults. Good examples: "可画雷达图", "可撑过组会前五分钟", "需要三位实习生标注", "能做成老板看板", "适合 workshop 海报".

Keep the artifact about methods, claims, benchmarks, application framing, and research incentives. Do not attack authors personally, invent private gossip, or rely on crude insults as the whole joke.

Return ONLY JSON with this exact shape:
{{
  "title": "...",
  "one_line_pitch": "...",
  "seed_paper": "{paper.title}",
  "commentary": "中文评语，一句话，幽默但保持项目卡片口吻",
  "display_tags": ["可画雷达图", "可撑过组会前五分钟", "需要三位实习生标注"],
  "reviewer_2_comment": "...",
  "score": {{
    "overall": 8.6,
    "metrics": {{
      "离谱度": 9.0,
      "论文味": 8.0,
      "跑偏丝滑度": 8.0,
      "审稿人破防值": 9.0,
      "组会存活率": 37,
      "大厂落地幻觉": 82
    }},
    "verdict": "..."
  }}
}}"""

    def _fallback_document(self, paper: ContentItemData, transcript: str) -> DeepShitProposalDocument:
        seed_title = paper.title or "Untitled Paper"
        transcript_hook = _extract_transcript_hook(transcript)
        idea_title = _fallback_idea_title(transcript_hook)
        document = DeepShitProposalDocument(
            title=f"{idea_title} Benchmark",
            one_line_pitch=(
                f"把《{_shorten(seed_title, 34)}》里的长期评估逻辑，"
                f"改造成「{idea_title}」的可量化排行榜。"
            ),
            seed_paper=seed_title,
            abstract=(
                "We present an application-facing evaluation protocol that transfers the "
                "task definition, claims, and metrics of the seed paper into a concrete "
                "scenario with baselines, ablations, and stability analysis."
            ),
            core_idea=(
                f"将原论文中的方法、评价对象和关键指标迁移到一组具体应用任务，"
                f"并把「{idea_title}」转化为核心行为信号和实验动机。"
            ),
            method=[
                "抽取原论文的任务定义、核心主张和评价指标，映射到目标应用场景。",
                f"将「{idea_title}」转化为可量化的行为信号，并构建主评价指标。",
                "报告 baseline、消融实验、稳定性和显著性分析，验证指标与应用目标的一致性。",
            ],
            evaluation_plan=[
                "在多组任务设置上比较基础模型、场景适配模型与指标校准模型。",
                "评估不同数据噪声、用户画像和上下文长度下的跨场景稳定性。",
                "通过消融实验验证主指标、场景约束和反馈机制的贡献。",
            ],
            why_reviewers_might_buy_it="该方向连接了 agent evaluation、benchmark 设计和应用场景验证，具备清晰的论文结构和演示价值。",
            limitations="该方案将高层应用叙事与代理指标强绑定，可能存在过度概括和外部效度不足。",
            reviewer_2_comment="动机还在路上，但 benchmark 的壳已经完整到不好拒。",
            commentary=DEFAULT_PROPOSAL_COMMENTARY,
            display_tags=DEFAULT_PROPOSAL_DISPLAY_TAGS.copy(),
            score={
                "overall": 8.4,
                "metrics": {
                    "离谱度": 8.8,
                    "论文味": 8.2,
                    "跑偏丝滑度": 8.5,
                    "审稿人破防值": 8.7,
                    "组会存活率": 42,
                    "大厂落地幻觉": 84,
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
