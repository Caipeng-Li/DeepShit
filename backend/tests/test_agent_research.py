from app.agents.research import AgentResearcher


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class FakeClient:
    def __init__(self, payload):
        self.payload = payload
        self.requests = []

    async def get(self, url, params=None, timeout=None):
        self.requests.append((url, params, timeout))
        return FakeResponse(self.payload)


async def test_researcher_extracts_markdown_paper_title():
    researcher = AgentResearcher()

    title = researcher.extract_title("📄 看看这个：\n\n**Can AI Be a Doctor?**\nAuthor A\n")

    assert title == "Can AI Be a Doctor?"


async def test_researcher_formats_openalex_author_and_institution_context():
    client = FakeClient(
        {
            "results": [
                {
                    "title": "Can AI Be a Doctor?",
                    "authorships": [
                        {
                            "author": {"display_name": "Ada Lovelace"},
                            "institutions": [{"display_name": "Example University"}],
                        }
                    ],
                    "cited_by_count": 42,
                    "publication_year": 2026,
                }
            ]
        }
    )
    researcher = AgentResearcher(client=client)

    context = await researcher.research("**Can AI Be a Doctor?**")

    assert "Academic source: OpenAlex" in context
    assert "Ada Lovelace" in context
    assert "Example University" in context
    assert "42 citations" in context


async def test_researcher_returns_safe_fallback_when_no_public_context_found():
    researcher = AgentResearcher(client=FakeClient({"results": []}))

    context = await researcher.research("no obvious title here")

    assert "No reliable public background found" in context
    assert "do not invent gossip" in context
