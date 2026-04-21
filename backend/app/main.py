from fastapi import FastAPI
from app.api.admin import router as admin_router
from app.api.chat import router as chat_router

app = FastAPI(title="DeepShit", version="0.1.0")
app.include_router(admin_router)
app.include_router(chat_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
