from datetime import datetime, timezone

import pytest

from app.providers.base import ContentItemData
from app.providers.persistence import persist_content_items


class _FakeScalarResult:
    def __init__(self, values):
        self._values = values

    def all(self):
        return self._values


class _FakeExecuteResult:
    def __init__(self, values):
        self._values = values

    def scalars(self):
        return _FakeScalarResult(self._values)


class _FakeSession:
    def __init__(self, existing_urls=None):
        self.existing_urls = existing_urls or []
        self.added = []
        self.committed = False

    async def execute(self, _query):
        return _FakeExecuteResult(self.existing_urls)

    def add_all(self, rows):
        self.added.extend(rows)

    async def commit(self):
        self.committed = True


@pytest.mark.asyncio
async def test_persist_content_items_skips_existing_urls():
    session = _FakeSession(existing_urls=["https://arxiv.org/abs/1"])
    now = datetime.now(timezone.utc)
    items = [
        ContentItemData(
            source="arxiv",
            type="paper",
            title="Existing paper",
            url="https://arxiv.org/abs/1",
            fetched_at=now,
        ),
        ContentItemData(
            source="arxiv",
            type="paper",
            title="New paper",
            summary="fresh",
            url="https://arxiv.org/abs/2",
            authors=["A. Researcher"],
            tags=["llm"],
            metadata={"score": 0.9},
            fetched_at=now,
        ),
    ]

    saved = await persist_content_items(session, items)

    assert saved == 1
    assert session.committed is True
    assert len(session.added) == 1
    assert session.added[0].title == "New paper"
    assert session.added[0].metadata_ == {"score": 0.9}
