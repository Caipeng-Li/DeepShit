import uuid
from datetime import datetime, timezone

from app.models.content_item import ContentItem
from app.schemas.content_item import ContentItemRead


def test_content_item_read_uses_metadata_alias():
    item = ContentItem(
        id=uuid.uuid4(),
        source="arxiv",
        type="paper",
        title="Attention Is All You Need",
        summary="Transformer paper",
        url="https://arxiv.org/abs/1706.03762",
        authors=["A. Researcher"],
        tags=["llm"],
        metadata_={"score": 0.91},
        fetched_at=datetime.now(timezone.utc),
    )

    content_item = ContentItemRead.model_validate(item)

    assert content_item.metadata == {"score": 0.91}

