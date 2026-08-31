import uuid
import random
import time
import asyncio
from sqlalchemy import desc, select
from app.agents.agent import Agent, AgentConfig
from app.agents.reply_engine import ReplyEngine
from app.agents.channel_bot import ChannelBot
from app.events.bus import EventBus
from app.events.payloads import message_event_data
from app.events.types import Event, EventType
from app.idea_factory.runner import DEEPSHIT_BOT_ID, DEEPSHIT_PROPOSAL_MARKER
from app.llm.router import LLMRouter
from app.database import async_session
from app.models.message import Message

DEFAULT_MAX_DISCUSSION_MESSAGES = 10
DEFAULT_SILENCE_THRESHOLD = 3
DISCUSSION_RESET_SECONDS = 300
MAX_AGENTS_PER_ROUND = 2
RECENT_CONTEXT_LIMIT = 12


class _DiscussionState:
    """Tracks per-channel discussion convergence."""
    def __init__(self):
        self.message_count = 0
        self.consecutive_skips = 0
        self.last_message_time = time.monotonic()
        self.pending_events: asyncio.Queue[Event] = asyncio.Queue()
        self.processor_running = False

    def record_reply(self):
        self.message_count += 1
        self.consecutive_skips = 0
        self.last_message_time = time.monotonic()

    def record_skip(self):
        self.consecutive_skips += 1

    def is_stale(self) -> bool:
        return (time.monotonic() - self.last_message_time) > DISCUSSION_RESET_SECONDS

    def should_stop(self) -> bool:
        return (self.message_count >= DEFAULT_MAX_DISCUSSION_MESSAGES
                or self.consecutive_skips >= DEFAULT_SILENCE_THRESHOLD)


class AgentManager:
    def __init__(self, event_bus: EventBus, llm: LLMRouter):
        self._agents: dict[uuid.UUID, Agent] = {}
        self._event_bus = event_bus
        self._llm = llm
        self._reply_engine = ReplyEngine(llm)
        self.channel_bot = ChannelBot()
        self._discussions: dict[uuid.UUID, _DiscussionState] = {}
        self._event_bus.subscribe(EventType.MESSAGE_POSTED, self._on_message_posted)
        self._event_bus.subscribe(EventType.USER_MESSAGE, self._on_user_message)
        self._event_bus.subscribe(EventType.AGENT_CONFIG_CHANGED, self._on_config_changed)

    def register_agent(self, config: AgentConfig) -> Agent:
        agent = Agent(config=config, reply_engine=self._reply_engine)
        self._agents[config.id] = agent
        return agent

    def get_agent(self, agent_id: uuid.UUID) -> Agent | None:
        return self._agents.get(agent_id)

    def list_agents(self) -> list[Agent]:
        return list(self._agents.values())

    def _get_discussion(self, channel_id: uuid.UUID) -> _DiscussionState:
        state = self._discussions.get(channel_id)
        if state is None or state.is_stale():
            state = _DiscussionState()
            self._discussions[channel_id] = state
        return state

    async def _on_message_posted(self, event: Event) -> None:
        if event.data.get("suppress_agent_replies"):
            return

        channel_id = uuid.UUID(event.data["channel_id"])
        sender_type = event.data.get("sender_type", "user")
        sender_id = event.data.get("sender_id")
        content = event.data.get("content", "")

        if sender_id == str(DEEPSHIT_BOT_ID):
            if content.startswith(DEEPSHIT_PROPOSAL_MARKER):
                discussion = self._discussions.get(channel_id)
                if discussion:
                    discussion.message_count = DEFAULT_MAX_DISCUSSION_MESSAGES
                    while not discussion.pending_events.empty():
                        try:
                            discussion.pending_events.get_nowait()
                        except asyncio.QueueEmpty:
                            break
            return

        discussion = self._get_discussion(channel_id)

        if sender_type == "user":
            discussion = _DiscussionState()
            self._discussions[channel_id] = discussion

        if discussion.should_stop():
            return

        discussion.pending_events.put_nowait(event)

        if not discussion.processor_running:
            discussion.processor_running = True
            asyncio.create_task(self._channel_processor(channel_id, discussion))

    async def _channel_processor(self, channel_id: uuid.UUID, discussion: _DiscussionState) -> None:
        """Single serial processor per channel — drains queued events one at a time."""
        try:
            while not discussion.should_stop():
                try:
                    event = discussion.pending_events.get_nowait()
                except asyncio.QueueEmpty:
                    break

                content = event.data.get("content", "")
                mentions = [uuid.UUID(m) for m in event.data.get("mentions", [])]
                sender_id = event.data.get("sender_id")
                candidates = []
                for agent in self._agents.values():
                    if not agent.config.is_active:
                        continue
                    if str(agent.id) == sender_id:
                        continue
                    if agent.should_process(channel_id, content, mentions):
                        candidates.append(agent)

                if not candidates:
                    discussion.record_skip()
                    continue

                picked = random.sample(candidates, min(len(candidates), MAX_AGENTS_PER_ROUND))
                print(f"[AgentManager] Channel {channel_id} "
                      f"(msgs={discussion.message_count}, skips={discussion.consecutive_skips}) "
                      f"→ {len(picked)}/{len(candidates)} agents picked")

                for agent in picked:
                    if discussion.should_stop():
                        break
                    context_messages = (
                        await self._load_recent_context_messages(channel_id)
                        or event.data.get("context_messages", content)
                    )
                    await self._agent_reply(agent, channel_id, context_messages, discussion)
        finally:
            discussion.processor_running = False

    async def _load_recent_context_messages(
        self,
        channel_id: uuid.UUID,
        limit: int = RECENT_CONTEXT_LIMIT,
    ) -> str:
        async with async_session() as session:
            result = await session.execute(
                select(Message)
                .where(Message.channel_id == channel_id)
                .order_by(desc(Message.created_at))
                .limit(limit)
            )
            messages = list(reversed(result.scalars().all()))

        lines = []
        for message in messages:
            content = (getattr(message, "content", None) or "").strip()
            if not content or content.startswith(DEEPSHIT_PROPOSAL_MARKER):
                continue
            sender = getattr(message, "sender_name", None) or getattr(message, "sender_type", None) or "unknown"
            lines.append(f"{sender}: {content}")
        return "\n".join(lines)

    async def _on_user_message(self, event: Event) -> None:
        await self._on_message_posted(event)

    async def _on_config_changed(self, event: Event) -> None:
        if "config" not in event.data:
            return
        config_data = dict(event.data["config"])
        config_data["id"] = uuid.UUID(str(config_data["id"]))
        config_data["channels"] = [uuid.UUID(str(channel_id)) for channel_id in config_data.get("channels", [])]
        new_config = AgentConfig(**config_data)
        agent = self._agents.get(new_config.id)
        if agent:
            agent.update_config(new_config)
        elif new_config.is_active:
            self.register_agent(new_config)

    async def _agent_reply(self, agent: Agent, channel_id: uuid.UUID, context_messages: str, discussion: _DiscussionState) -> None:
        try:
            print(f"[AgentManager] {agent.name} calling LLM...")
            decision = await agent.process_message(channel_id, context_messages)
            print(f"[AgentManager] {agent.name} LLM returned: will_reply={decision.will_reply}")
            if decision.will_reply and decision.content:
                discussion.record_reply()
                delay = max(decision.delay_seconds, random.uniform(1.0, 2.0))
                await asyncio.sleep(delay)
                async with async_session() as session:
                    msg = Message(
                        channel_id=channel_id, sender_type="agent",
                        sender_id=agent.id, sender_name=agent.name,
                        content=decision.content,
                    )
                    session.add(msg)
                    await session.commit()
                    await session.refresh(msg)
                await self._event_bus.publish(Event(
                    type=EventType.MESSAGE_POSTED,
                    data=message_event_data(msg, tone=decision.tone),
                ))
            else:
                discussion.record_skip()
        except Exception as e:
            print(f"[AgentManager] {agent.name} error: {e}")
