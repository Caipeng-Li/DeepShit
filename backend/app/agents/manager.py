import uuid
import asyncio
from app.agents.agent import Agent, AgentConfig
from app.agents.reply_engine import ReplyEngine
from app.agents.channel_bot import ChannelBot
from app.events.bus import EventBus
from app.events.types import Event, EventType
from app.llm.router import LLMRouter

class AgentManager:
    def __init__(self, event_bus: EventBus, llm: LLMRouter):
        self._agents: dict[uuid.UUID, Agent] = {}
        self._event_bus = event_bus
        self._llm = llm
        self._reply_engine = ReplyEngine(llm)
        self.channel_bot = ChannelBot()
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

    async def _on_message_posted(self, event: Event) -> None:
        channel_id = uuid.UUID(event.data["channel_id"])
        content = event.data.get("content", "")
        mentions = [uuid.UUID(m) for m in event.data.get("mentions", [])]
        sender_id = event.data.get("sender_id")
        context_messages = event.data.get("context_messages", content)
        for agent in self._agents.values():
            if not agent.config.is_active:
                continue
            if str(agent.id) == sender_id:
                continue
            if agent.should_process(channel_id, content, mentions):
                asyncio.create_task(self._agent_reply(agent, channel_id, context_messages))

    async def _on_user_message(self, event: Event) -> None:
        await self._on_message_posted(event)

    async def _on_config_changed(self, event: Event) -> None:
        agent_id = uuid.UUID(event.data["agent_id"])
        agent = self._agents.get(agent_id)
        if agent and "config" in event.data:
            config_data = event.data["config"]
            new_config = AgentConfig(**config_data)
            agent.update_config(new_config)

    async def _agent_reply(self, agent: Agent, channel_id: uuid.UUID, context_messages: str) -> None:
        decision = await agent.process_message(channel_id, context_messages)
        if decision.will_reply and decision.content:
            if decision.delay_seconds > 0:
                await asyncio.sleep(decision.delay_seconds)
            await self._event_bus.publish(Event(
                type=EventType.MESSAGE_POSTED,
                data={
                    "channel_id": str(channel_id), "sender_type": "agent", "sender_id": str(agent.id),
                    "sender_name": agent.name, "content": decision.content, "tone": decision.tone, "mentions": [],
                },
            ))
