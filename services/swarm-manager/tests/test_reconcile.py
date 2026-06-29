"""Reconcile endpoint test — recycle stale agents + QEDO score."""

import time

import httpx


async def test_reconcile_recycles_stale_agents(load_service):
    main = load_service("swarm-manager")
    main.agents.clear()
    main.assignments.clear()
    main.reconciliation_log.clear()
    main.ultra_mode = False

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        spawn = await client.post("/api/swarm/spawn", json={"role": "worker", "count": 2})
        spawn.raise_for_status()
        ids = [a["agent_id"] for a in spawn.json()["spawned"]]
        # Backdate one agent past the 300s recycle threshold.
        main.agents[ids[0]]["spawned_at"] = time.time() - 1000
        main.agents[ids[0]]["task_count"] = 0

        r = await client.post("/api/swarm/reconcile", json={"scope": "all"})

    assert r.status_code == 200
    body = r.json()
    assert body["agents_checked"] == 2
    assert body["agents_recycled"] == 1
    assert main.agents[ids[0]]["status"] == "recycled"
    assert main.agents[ids[1]]["status"] == "active"
    assert body["gate"] in {"OPTIMAL", "STABLE", "DEGRADED"}
    assert len(main.reconciliation_log) == 1


async def test_reconcile_scope_role_filters(load_service):
    main = load_service("swarm-manager")
    main.agents.clear()
    main.assignments.clear()
    main.reconciliation_log.clear()
    main.ultra_mode = False

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        await client.post("/api/swarm/spawn", json={"role": "worker", "count": 2})
        await client.post("/api/swarm/spawn", json={"role": "scout", "count": 1})

        r = await client.post("/api/swarm/reconcile", json={"scope": "role", "target": "worker"})

    assert r.status_code == 200
    assert r.json()["agents_checked"] == 2
