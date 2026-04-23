import uuid
from dataclasses import dataclass
from app.agents.attention_filter import AttentionFilter, AttentionContext
from app.agents.research import AgentResearcher
from app.agents.reply_engine import ReplyEngine, ReplyDecision
from app.agents.memory import MemoryManager

@dataclass
class AgentConfig:
    id: uuid.UUID
    name: str
    personality: str
    speaking_style: str
    research_interests: list[str]
    reply_tendency: float
    aggression: float
    humor: float
    gossip_level: float
    model: str
    content_rating: str
    channels: list[uuid.UUID]
    api_key: str | None = None
    api_base_url: str | None = None
    is_active: bool = True

class Agent:
    def __init__(self, config: AgentConfig, reply_engine: ReplyEngine, researcher: AgentResearcher | None = None):
        self.config = config
        self.memory = MemoryManager()
        self._reply_engine = reply_engine
        self._researcher = researcher
        self._attention_filter = AttentionFilter()
        self._last_active_minutes: dict[uuid.UUID, int] = {}

    @property
    def id(self) -> uuid.UUID:
        return self.config.id

    @property
    def name(self) -> str:
        return self.config.name

    def should_process(self, channel_id: uuid.UUID, content: str, mentions: list[uuid.UUID]) -> bool:
        ctx = AttentionContext(
            agent_profile={"id": self.config.id, "research_interests": self.config.research_interests, "reply_tendency": self.config.reply_tendency, "channels": self.config.channels},
            channel_id=channel_id, message_content=content, mentions=mentions,
            agent_last_active_minutes=self._last_active_minutes.get(channel_id, 999),
        )
        return self._attention_filter.should_process(ctx)

    async def process_message(self, channel_id: uuid.UUID, context_messages: str) -> ReplyDecision:
        memory_entries = self.memory.get_context(channel_id=channel_id)
        memory_text = "\n".join(e.content for e in memory_entries) if memory_entries else "(no memories)"
        research_context = "(no external research)"
        if self.config.name == "Scholar Tea" and self._researcher is not None:
            research_context = await self._researcher.research(context_messages)
        decision = await self._reply_engine.decide_and_reply(
            agent_name=self.config.name, personality=self.config.personality, speaking_style=self.config.speaking_style,
            research_interests=self.config.research_interests, model=self.config.model,
            api_key=self.config.api_key, api_base_url=self.config.api_base_url,
            context_messages=context_messages, memory_context=memory_text, research_context=research_context,
        )
        if decision.will_reply:
            self._last_active_minutes[channel_id] = 0
        return decision

    def update_config(self, config: AgentConfig) -> None:
        self.config = config
