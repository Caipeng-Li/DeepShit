import pytest

from app import main


@pytest.mark.asyncio
async def test_lifespan_loads_agents_before_listening_for_events(monkeypatch):
    calls = []

    async def fake_load_agents():
        calls.append("load_agents")

    async def fake_start():
        calls.append("event_bus_start")

    async def fake_stop():
        calls.append("event_bus_stop")

    monkeypatch.setattr(main, "_load_agents", fake_load_agents)
    monkeypatch.setattr(main.event_bus, "start", fake_start)
    monkeypatch.setattr(main.event_bus, "stop", fake_stop)

    async with main.lifespan(None):
        pass

    assert calls == ["load_agents", "event_bus_start", "event_bus_stop"]
