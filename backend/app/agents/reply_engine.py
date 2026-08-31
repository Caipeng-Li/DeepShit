import json
import re
from dataclasses import dataclass
from app.llm.router import LLMRouter

@dataclass
class ReplyDecision:
    will_reply: bool
    tone: str = "normal"
    content: str | None = None
    reply_to: str | None = None
    delay_seconds: float = 0.0


_CRINGEY_HANDOFF_PREFIX_RE = re.compile(
    r"^(?:行|好|收到|可以|ok|OK)?[，,、\s]*"
    r"(?:这(?:个)?需求(?:我)?接(?:了)?|需求我接|我来接|我接了|这活我接)"
    r"[：:，,、\s]*"
)


def _sanitize_agent_reply_content(content: str | None) -> str | None:
    if content is None:
        return None
    cleaned = _CRINGEY_HANDOFF_PREFIX_RE.sub("", content.strip(), count=1).strip()
    return cleaned or content.strip()

DECISION_PROMPT_TEMPLATE = """你是 {agent_name}，一个论文讨论群里的奇葩成员。

你的人设：
{personality}

你的说话风格：
{speaking_style}

你关注的方向：{research_interests}

最近的对话：
{context_messages}

记忆：
{memory_context}

额外上下文：
{research_context}

任务：
对最后一条消息做出反应。你必须完全沉浸在自己的人设里说话——你的语气、用词、思维方式都要符合你的角色。从种子论文或对话里抓一个具体细节，用你自己的方式把它推向更离谱或更像论文的方向。

要求：
- 短！一两句话，像群聊里的一条消息，不是写作文
- 用你自己的语气和口癖，不要像正常人一样说话
- 不要解释自己为什么这么说，直接说
- 不要人身攻击作者，不要编造私人八卦

用 JSON 回复：
{{"will_reply": true, "tone": "normal", "content": "你的回复", "delay_seconds": 1.0}}"""

class ReplyEngine:
    def __init__(self, llm: LLMRouter):
        self._llm = llm

    async def decide_and_reply(self, agent_name: str, personality: str, speaking_style: str, research_interests: list[str], model: str, context_messages: str, memory_context: str, research_context: str = "(no external research)", api_key: str | None = None, api_base_url: str | None = None) -> ReplyDecision:
        prompt = DECISION_PROMPT_TEMPLATE.format(
            agent_name=agent_name, personality=personality, speaking_style=speaking_style,
            research_interests=", ".join(research_interests), research_context=research_context,
            context_messages=context_messages, memory_context=memory_context,
        )
        extra = {}
        if api_key:
            extra["api_key"] = api_key
        if api_base_url:
            extra["api_base"] = api_base_url
        response = await self._llm.chat(model=model, messages=[{"role": "user", "content": prompt}], temperature=0.85, max_tokens=420, **extra)
        print(f"[ReplyEngine] {agent_name} raw response: {response[:200]}")
        try:
            cleaned = re.sub(r"```(?:json)?\s*", "", response).strip().rstrip("`")
            data = json.loads(cleaned)
            return ReplyDecision(
                will_reply=data.get("will_reply", False),
                tone=data.get("tone", "normal"),
                content=_sanitize_agent_reply_content(data.get("content")),
                delay_seconds=data.get("delay_seconds", 1.0),
            )
        except (json.JSONDecodeError, KeyError):
            return ReplyDecision(will_reply=False)
