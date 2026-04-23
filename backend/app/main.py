from contextlib import asynccontextmanager

import socketio as socketio_lib

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from app.api.admin import router as admin_router
from app.api.chat import router as chat_router
from app.realtime.socketio_server import sio, broadcast_message
from app.database import async_session
from app.models import AgentProfile
from app.events.bus import EventBus
from app.events.types import Event, EventType
from app.agents.agent import AgentConfig
from app.agents.manager import AgentManager
from app.llm.router import LLMRouter
from app.config import settings
from app.content.dispatcher import ContentDispatcher


event_bus = EventBus(redis_url=settings.redis_url, enable_redis=True)
llm_router = LLMRouter()
agent_manager = AgentManager(event_bus=event_bus, llm=llm_router)
content_dispatcher = ContentDispatcher(event_bus=event_bus, session_factory=async_session)

_agents_loaded = False


async def _forward_to_websocket(event: Event) -> None:
    if event.type not in {EventType.MESSAGE_POSTED, EventType.USER_MESSAGE}:
        return
    channel_id = event.data.get("channel_id", "")
    if channel_id:
        await broadcast_message(channel_id, event.data)


event_bus.subscribe(EventType.MESSAGE_POSTED, _forward_to_websocket)
event_bus.subscribe(EventType.USER_MESSAGE, _forward_to_websocket)
event_bus.subscribe(EventType.CONTENT_ARRIVED, content_dispatcher.handle_content_arrived)


async def _load_agents():
    global _agents_loaded
    if _agents_loaded:
        return
    try:
        async with async_session() as session:
            result = await session.execute(select(AgentProfile).where(AgentProfile.is_active == True))
            profiles = result.scalars().all()
            for p in profiles:
                config = AgentConfig(
                    id=p.id, name=p.name, personality=p.personality,
                    speaking_style=p.speaking_style,
                    research_interests=p.research_interests or [],
                    reply_tendency=p.reply_tendency, aggression=p.aggression,
                    humor=p.humor, gossip_level=p.gossip_level,
                    model=p.model, content_rating=p.content_rating,
                    channels=p.channels or [],
                    api_key=p.api_key, api_base_url=p.api_base_url,
                )
                agent_manager.register_agent(config)
            print(f"Loaded {len(profiles)} agents")
            _agents_loaded = True
    except Exception as e:
        print(f"Error loading agents: {e}")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await _load_agents()
    await event_bus.start()
    try:
        yield
    finally:
        await event_bus.stop()


app = FastAPI(title="DeepShit", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(admin_router)
app.include_router(chat_router)


@app.middleware("http")
async def ensure_agents_loaded(request, call_next):
    await _load_agents()
    return await call_next(request)


socket_app = socketio_lib.ASGIApp(sio, other_asgi_app=app)


@app.get("/health")
async def health():
    return {"status": "ok"}
