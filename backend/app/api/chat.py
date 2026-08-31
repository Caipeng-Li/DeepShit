import json
import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse

RUNS_DIR = Path(__file__).resolve().parents[2] / "data" / "runs"
from sqlalchemy import delete, desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.models.agent_profile import AgentProfile
from app.models.message import Message
from app.models.channel import Channel
from app.schemas.agent_profile import AgentSummaryRead
from app.schemas.channel import ChannelRead
from app.schemas.message import MessageCreate, MessageRead
from app.events.bus import EventBus
from app.events.payloads import message_event_data
from app.events.types import Event, EventType
from app.idea_factory.runner import IdeaFactoryRunStarted, IdeaFactoryRunner

router = APIRouter(prefix="/chat", tags=["chat"])

def get_event_bus() -> EventBus:
    from app.main import event_bus
    return event_bus

def get_idea_factory_runner(bus: EventBus = Depends(get_event_bus)) -> IdeaFactoryRunner:
    from app.database import async_session
    from app.main import llm_router

    return IdeaFactoryRunner(
        session_factory=async_session,
        event_bus=bus,
        llm=llm_router,
    )

@router.get("/channels", response_model=list[ChannelRead])
async def list_channels(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Channel))
    return result.scalars().all()

@router.get("/agents", response_model=list[AgentSummaryRead])
async def list_public_agents(session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(AgentProfile).where(AgentProfile.is_active.is_(True)).order_by(AgentProfile.name.asc())
    )
    return result.scalars().all()

@router.get("/channels/{channel_id}/messages", response_model=list[MessageRead])
async def get_messages(channel_id: uuid.UUID, limit: int = Query(default=50, le=200), before: uuid.UUID | None = None, session: AsyncSession = Depends(get_session)):
    query = select(Message).where(Message.channel_id == channel_id).order_by(desc(Message.created_at)).limit(limit)
    if before:
        ref = await session.get(Message, before)
        if ref:
            query = query.where(Message.created_at < ref.created_at)
    result = await session.execute(query)
    messages = result.scalars().all()
    return list(reversed(messages))

@router.delete("/channels/{channel_id}/messages")
async def clear_channel_messages(channel_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    result = await session.execute(delete(Message).where(Message.channel_id == channel_id))
    await session.commit()
    return {"deleted": result.rowcount or 0}

@router.post("/messages", response_model=MessageRead)
async def send_message(data: MessageCreate, session: AsyncSession = Depends(get_session), bus: EventBus = Depends(get_event_bus)):
    msg = Message(channel_id=data.channel_id, thread_id=data.thread_id, sender_type="user", sender_id=uuid.uuid4(), sender_name="User", reply_to=data.reply_to, content=data.content)
    session.add(msg)
    await session.commit()
    await session.refresh(msg)
    await bus.publish(Event(
        type=EventType.USER_MESSAGE,
        data=message_event_data(msg),
    ))
    return msg

@router.post(
    "/channels/{channel_id}/idea-factory/runs",
    response_model=IdeaFactoryRunStarted,
    status_code=status.HTTP_202_ACCEPTED,
)
async def start_idea_factory_run(
    channel_id: uuid.UUID,
    runner: IdeaFactoryRunner = Depends(get_idea_factory_runner),
) -> IdeaFactoryRunStarted:
    try:
        return await runner.start(channel_id)
    except ValueError as exc:
        message = str(exc)
        status_code = status.HTTP_404_NOT_FOUND if "not found" in message.lower() else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=message) from exc


@router.get("/runs")
async def list_runs():
    if not RUNS_DIR.exists():
        return []
    files = sorted(RUNS_DIR.glob("*.json"), reverse=True)
    runs = []
    for f in files[:50]:
        try:
            data = json.loads(f.read_text())
            runs.append({
                "id": data.get("id", f.stem),
                "timestamp": data.get("timestamp"),
                "paper_title": data.get("seed_paper", {}).get("title"),
                "proposal_title": data.get("proposal", {}).get("title"),
            })
        except (json.JSONDecodeError, KeyError):
            continue
    return runs


@router.get("/runs/{run_id}")
async def get_run(run_id: str):
    filepath = RUNS_DIR / f"{run_id}.json"
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="Run not found")
    data = json.loads(filepath.read_text())
    return JSONResponse(content=data)
