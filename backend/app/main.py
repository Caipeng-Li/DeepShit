import socketio as socketio_lib
from contextlib import asynccontextmanager

from fastapi import FastAPI
from app.api.admin import router as admin_router
from app.api.chat import router as chat_router
from app.realtime.socketio_server import sio, broadcast_message
from app.events.bus import EventBus
from app.events.types import Event, EventType
from app.agents.manager import AgentManager
from app.llm.router import LLMRouter


event_bus = EventBus()
llm_router = LLMRouter()
agent_manager = AgentManager(event_bus=event_bus, llm=llm_router)


async def _forward_to_websocket(event: Event) -> None:
    if event.type == EventType.MESSAGE_POSTED:
        channel_id = event.data.get("channel_id", "")
        await broadcast_message(channel_id, event.data)


@asynccontextmanager
async def lifespan(app: FastAPI):
    event_bus.subscribe(EventType.MESSAGE_POSTED, _forward_to_websocket)
    yield


app = FastAPI(title="DeepShit", version="0.1.0", lifespan=lifespan)
app.include_router(admin_router)
app.include_router(chat_router)

socket_app = socketio_lib.ASGIApp(sio, other_asgi_app=app)


@app.get("/health")
async def health():
    return {"status": "ok"}
