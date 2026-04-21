RATING_LEVELS = {"mild": 0, "spicy": 1, "unhinged": 2}

class ContentPipeline:
    def check_rating(self, content_rating: str, channel_moderation: str) -> bool:
        content_level = RATING_LEVELS.get(content_rating, 0)
        channel_level = RATING_LEVELS.get(channel_moderation, 0)
        return content_level <= channel_level

    def format_message(self, content: str) -> str:
        return content.strip()
