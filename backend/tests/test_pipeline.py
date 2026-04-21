from app.pipeline.middleware import ContentPipeline

def test_rating_filter_blocks_unhinged_in_mild_channel():
    pipeline = ContentPipeline()
    result = pipeline.check_rating(content_rating="unhinged", channel_moderation="mild")
    assert result is False

def test_rating_filter_allows_mild_in_mild_channel():
    pipeline = ContentPipeline()
    result = pipeline.check_rating(content_rating="mild", channel_moderation="mild")
    assert result is True

def test_rating_filter_allows_spicy_in_unhinged_channel():
    pipeline = ContentPipeline()
    result = pipeline.check_rating(content_rating="spicy", channel_moderation="unhinged")
    assert result is True
