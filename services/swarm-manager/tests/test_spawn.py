"""Spawn endpoint tests — count bounds + ORCID-gated ultra mode."""

import httpx


async def _spawn(client, body, headers=None):
    return await client.post("/api/swarm/spawn", json=body, headers=headers or {})


async def test_spawn_count_must_be_in_range(load_service):
    main = load_service("swarm-manager")
    main.agents.clear()
    main.ultra_mode = False

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        too_high = await _spawn(client, {"role": "worker", "count": 99})
        too_low = await _spawn(client, {"role": "worker", "count": 0})
    assert too_high.status_code == 422
    assert too_low.status_code == 422


async def test_spawn_unknown_role_returns_400(load_service):
    main = load_service("swarm-manager")
    main.agents.clear()
    main.ultra_mode = False

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await _spawn(client, {"role": "ninja", "count": 1})
    assert r.status_code == 400
    assert "Unknown role" in r.json()["detail"]


async def test_spawn_ultra_without_orcid_returns_403(load_service):
    main = load_service("swarm-manager")
    main.agents.clear()
    main.ultra_mode = False

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await _spawn(client, {"role": "worker", "count": 1, "ultra": True})
    assert r.status_code == 403
    assert main.ultra_mode is False
    assert main.agents == {}


async def test_spawn_ultra_with_orcid_succeeds(load_service):
    main = load_service("swarm-manager")
    main.agents.clear()
    main.ultra_mode = False

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await _spawn(
            client,
            {"role": "worker", "count": 2, "ultra": True},
            headers={"X-PyraClaw-ORCID": main.SOVEREIGN_ORCID},
        )
    assert r.status_code == 200
    body = r.json()
    assert body["ultra_mode"] is True
    assert len(body["spawned"]) == 2


async def test_spawn_normal_path_no_orcid_required(load_service):
    main = load_service("swarm-manager")
    main.agents.clear()
    main.ultra_mode = False

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await _spawn(client, {"role": "scout", "count": 3})
    assert r.status_code == 200
    body = r.json()
    assert len(body["spawned"]) == 3
    assert body["ultra_mode"] is False
