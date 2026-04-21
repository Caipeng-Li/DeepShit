from app.providers.base import ContentItemData

class ChannelBot:
    def format_content_message(self, item: ContentItemData, importance: float = 0.5) -> tuple[str, bool]:
        if importance >= 0.8:
            prefix = "🔥 **重磅论文来了！@all**\n\n"
            at_all = True
        elif importance >= 0.5:
            prefix = "📄 看看这个，挺有意思的：\n\n"
            at_all = False
        else:
            prefix = "随便丢一篇：\n\n"
            at_all = False
        authors = ", ".join(item.authors[:3])
        if len(item.authors) > 3:
            authors += f" et al. ({len(item.authors)} authors)"
        summary = item.summary[:300] + "..." if item.summary and len(item.summary) > 300 else (item.summary or "")
        msg = f"{prefix}**{item.title}**\n{authors}\n\n{summary}\n\n🔗 {item.url}"
        return msg, at_all

    def score_content(self, item: ContentItemData, domain_keywords: list[str]) -> float:
        score = 0.3
        title_lower = (item.title or "").lower()
        summary_lower = (item.summary or "").lower()
        for kw in domain_keywords:
            kw_lower = kw.lower()
            if kw_lower in title_lower:
                score += 0.2
            if kw_lower in summary_lower:
                score += 0.1
        return min(score, 1.0)
