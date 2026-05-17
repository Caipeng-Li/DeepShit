from celery import Celery
from celery.schedules import crontab
from app.config import settings

celery_app = Celery(
    "deepshit",
    broker=settings.redis_url,
    include=["tasks.fetch_papers", "tasks.idle_chat"],
)
celery_app.conf.beat_schedule = {
    "fetch-daily-papers": {"task": "tasks.fetch_papers.fetch_daily_papers", "schedule": crontab(hour=9, minute=0)},
    "idle-chat-trigger": {"task": "tasks.idle_chat.trigger_idle_chat", "schedule": crontab(minute="*/30")},
}
celery_app.conf.timezone = "Asia/Shanghai"
