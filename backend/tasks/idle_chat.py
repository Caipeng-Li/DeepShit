import random
from tasks.celery_app import celery_app

CHAT_SEEDS = [
    "最近有没有什么新的研究方向让你们觉得很interesting？",
    "你们说，五年后LLM会是什么样子？",
    "今天有人看到什么好玩的repo吗？",
    "大家觉得reasoning和planning哪个更重要？",
    "最近看了一篇很有意思的论文，想跟大家聊聊...",
]

@celery_app.task
def trigger_idle_chat():
    if random.random() < 0.3:
        seed = random.choice(CHAT_SEEDS)
        print(f"Idle chat triggered: {seed}")
        return seed
    return None
