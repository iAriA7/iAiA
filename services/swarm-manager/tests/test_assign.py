"""Assign endpoint tests — RSFS gating + QDP capsule shape."""

import httpx


async def _spawn_one(main):
    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.post("/api/swarm/spawn", json={"role": "worker", "count": 1})
    return r.json()["spawned"][0]["agent_id"]


async def test_assign_to_unknown_agent_returns_404(load_service):
    main = load_service("swarm-manager")
    main.agents.clear()
    main.assignments.clear()
    main.ultra_mode = False

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.post(
            "/api/swarm/assign",
            json={"agent_id": "ghost-001", "task": "x", "priority": 5},
        )
    assert r.status_code == 404


async def test_assign_pass_gate_returns_capsule(load_service):
    main = load_service("swarm-manager")
    main.agents.clear()
    main.assignments.clear()
    main.ultra_mode = False

    agent_id = await _spawn_one(main)

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.post(
            "/api/swarm/assign",
            json={"agent_id": agent_id, "task": "process-batch", "priority": 5},
        )

    assert r.status_code in (200, 409)
    if r.status_code == 200:
        body = r.json()
        assert body["status"] == "assigned"
        assert body["gate"] in {"PASS", "HOLD"}
        cap = body["capsule"]
        assert set(cap["payload_digest"].keys()) == {"sha256", "sha512", "sha3_256", "sha3_512"}
        assert cap["attestation"]["orcid"] == "0009-0001-9561-5483"
        assert cap["rsfs_gate"] == body["gate"]


async def test_assign_priority_must_be_in_range(load_service):
    main = load_service("swarm-manager")
    main.agents.clear()
    main.assignments.clear()
    main.ultra_mode = False
    agent_id = await _spawn_one(main)

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.post(
            "/api/swarm/assign",
            json={"agent_id": agent_id, "task": "x", "priority": 99},
        )
    assert r.status_code == 422


async def test_assign_recycled_agent_returns_409(load_service):
    main = load_service("swarm-manager")
    main.agents.clear()
    main.assignments.clear()
    main.ultra_mode = False
    agent_id = await _spawn_one(main)
    main.agents[agent_id]["status"] = "recycled"

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.post(
            "/api/swarm/assign",
            json={"agent_id": agent_id, "task": "x", "priority": 5},
        )
    assert r.status_code == 409
