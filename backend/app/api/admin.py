import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.models.agent_profile import AgentProfile
from app.models.channel import Channel
from app.schemas.agent_profile import AgentProfileCreate, AgentProfileRead, AgentProfileUpdate
from app.schemas.channel import ChannelCreate, ChannelRead, ChannelUpdate

router = APIRouter(prefix="/admin", tags=["admin"])

@router.post("/agents", response_model=AgentProfileRead)
async def create_agent(data: AgentProfileCreate, session: AsyncSession = Depends(get_session)):
    agent = AgentProfile(**data.model_dump())
    session.add(agent)
    await session.commit()
    await session.refresh(agent)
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
async def update_agent(agent_id: uuid.UUID, data: AgentProfileUpdate, session: AsyncSession = Depends(get_session)):
    agent = await session.get(AgentProfile, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(agent, key, value)
    await session.commit()
    await session.refresh(agent)
    return agent

@router.delete("/agents/{agent_id}")
async def delete_agent(agent_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    agent = await session.get(AgentProfile, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    await session.delete(agent)
    await session.commit()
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
