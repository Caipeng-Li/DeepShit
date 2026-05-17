import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.events.bus import EventBus
from app.events.types import Event, EventType
from app.models.agent_profile import AgentProfile
from app.models.channel import Channel
from app.schemas.agent_profile import AgentProfileCreate, AgentProfileRead, AgentProfileUpdate
from app.schemas.channel import ChannelCreate, ChannelRead, ChannelUpdate

router = APIRouter(prefix="/admin", tags=["admin"])

def get_event_bus() -> EventBus:
    from app.main import event_bus
    return event_bus

def _agent_config_payload(agent: AgentProfile, is_active: bool | None = None) -> dict:
    return {
        "id": str(agent.id),
        "name": agent.name,
        "personality": agent.personality,
        "speaking_style": agent.speaking_style,
        "research_interests": agent.research_interests or [],
        "reply_tendency": agent.reply_tendency,
        "aggression": agent.aggression,
        "humor": agent.humor,
        "gossip_level": agent.gossip_level,
        "model": agent.model,
        "content_rating": agent.content_rating,
        "channels": [str(channel_id) for channel_id in (agent.channels or [])],
        "api_key": agent.api_key,
        "api_base_url": agent.api_base_url,
        "is_active": agent.is_active if is_active is None else is_active,
    }

async def _publish_agent_config_changed(bus: EventBus, agent: AgentProfile, is_active: bool | None = None) -> None:
    await bus.publish(Event(
        type=EventType.AGENT_CONFIG_CHANGED,
        data={"agent_id": str(agent.id), "config": _agent_config_payload(agent, is_active=is_active)},
    ))

@router.post("/agents", response_model=AgentProfileRead)
async def create_agent(data: AgentProfileCreate, session: AsyncSession = Depends(get_session), bus: EventBus = Depends(get_event_bus)):
    agent = AgentProfile(**data.model_dump())
    session.add(agent)
    await session.commit()
    await session.refresh(agent)
    await _publish_agent_config_changed(bus, agent)
    return agent

@router.get("/agents", response_model=list[AgentProfileRead])
async def list_agents(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(AgentProfile))
    return result.scalars().all()

@router.get("/agents/{agent_id}", response_model=AgentProfileRead)
async def get_agent(agent_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    agent = await session.get(AgentProfile, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent

@router.patch("/agents/{agent_id}", response_model=AgentProfileRead)
async def update_agent(agent_id: uuid.UUID, data: AgentProfileUpdate, session: AsyncSession = Depends(get_session), bus: EventBus = Depends(get_event_bus)):
    agent = await session.get(AgentProfile, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(agent, key, value)
    await session.commit()
    await session.refresh(agent)
    await _publish_agent_config_changed(bus, agent)
    return agent

@router.delete("/agents/{agent_id}")
async def delete_agent(agent_id: uuid.UUID, session: AsyncSession = Depends(get_session), bus: EventBus = Depends(get_event_bus)):
    agent = await session.get(AgentProfile, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    inactive_payload_agent = agent
    await session.delete(agent)
    await session.commit()
    await _publish_agent_config_changed(bus, inactive_payload_agent, is_active=False)
    return {"ok": True}

@router.post("/channels", response_model=ChannelRead)
async def create_channel(data: ChannelCreate, session: AsyncSession = Depends(get_session)):
    channel = Channel(**data.model_dump())
    session.add(channel)
    await session.commit()
    await session.refresh(channel)
    return channel

@router.get("/channels", response_model=list[ChannelRead])
async def list_channels(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Channel))
    return result.scalars().all()

@router.patch("/channels/{channel_id}", response_model=ChannelRead)
async def update_channel(channel_id: uuid.UUID, data: ChannelUpdate, session: AsyncSession = Depends(get_session)):
    channel = await session.get(Channel, channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(channel, key, value)
    await session.commit()
    await session.refresh(channel)
    return channel

@router.delete("/channels/{channel_id}")
async def delete_channel(channel_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    channel = await session.get(Channel, channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")
    await session.delete(channel)
    await session.commit()
    return {"ok": True}
