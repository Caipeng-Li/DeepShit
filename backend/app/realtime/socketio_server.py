import socketio

sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins="*")

@sio.event
async def connect(sid, environ):
    print(f"Client connected: {sid}")

@sio.event
async def disconnect(sid):
    print(f"Client disconnected: {sid}")

@sio.event
async def join_channel(sid, data):
    channel_id = data.get("channel_id")
    if channel_id:
        await sio.enter_room(sid, channel_id)
        await sio.emit("joined", {"channel_id": channel_id}, room=sid)

@sio.event
async def leave_channel(sid, data):
    channel_id = data.get("channel_id")
    if channel_id:
        await sio.leave_room(sid, channel_id)

async def broadcast_message(channel_id: str, message: dict):
    await sio.emit("new_message", message, room=channel_id)
