import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.models.message import Message
from app.models.channel import Channel
from app.schemas.message import MessageCreate, MessageRead

router = APIRouter(prefix="/chat", tags=["chat"])

@router.get("/channels", response_model=list[dict])
async def list_channels(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Channel))
    channels = result.scalars().all()
    return [{"id": str(c.id), "name": c.name, "description": c.description} for c in channels]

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

@router.post("/messages", response_model=MessageRead)
async def send_message(data: MessageCreate, session: AsyncSession = Depends(get_session)):
    msg = Message(channel_id=data.channel_id, thread_id=data.thread_id, sender_type="user", sender_id=uuid.uuid4(), reply_to=data.reply_to, content=data.content)
    session.add(msg)
    await session.commit()
    await session.refresh(msg)
    return msg
