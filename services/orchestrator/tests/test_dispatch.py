"""Dispatch flow tests for the orchestrator pyra3in1 pipeline."""

import httpx


def _sense_response():
    return {
        "map_id": "m1",
        "signal_id": "s1",
        "cortex_response": {"dominant_layer": "L2-external-granular", "owl_pathway": []},
        "recommended_agents": ["scout", "validator"],
        "dominant_owl_region": "owl-vision-l",
        "phi": 0.85,
        "gate": "PASS",
        "capsule": {"capsule_id": "c1"},
        "timestamp": 0.0,
    }


def _swarm_response():
    return {
        "assignment_id": "a1",
        "agent_id": "scout-1",
        "task": "t1",
        "status": "assigned",
        "gate": "PASS",
        "capsule": {"capsule_id": "c2"},
        "timestamp": 0.0,
    }


async def _dispatch(main, **overrides):
    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        body = {
            "task_id": "t-1",
            "signal_type": "visual",
            "intensity": 0.8,
            "priority": 5,
            **overrides,
        }
        return await client.post("/api/orchestrator/dispatch", json=body)


async def test_dispatch_pass_gate_increments_all_three_counters(load_service, mock_httpx):
    main = load_service("orchestrator")
    main.counters.update({"sense": 0, "decide": 0, "act": 0})
    main.dispatch_log.clear()

    mock_httpx(main, [
        ("POST", "/api/obms/analyze-topology", 200, _sense_response()),
        ("POST", "/api/rsfs/evaluate", 200, {"gate": "PASS", "C": 80.0}),
        ("POST", "/api/swarm/assign", 200, _swarm_response()),
    ])

    r = await _dispatch(main, target_agent_id="scout-1")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["gate"] == "PASS"
    assert body["task_id"] == "t-1"
    assert main.counters["sense"] == 1
    assert main.counters["decide"] == 1
    assert main.counters["act"] == 1
    cap = body["capsule"]
    assert set(cap["payload_digest"].keys()) == {"sha256", "sha512", "sha3_256", "sha3_512"}
    assert cap["attestation"]["orcid"] == "0009-0001-9561-5483"
    assert cap["rsfs_gate"] == "PASS"


async def test_dispatch_fail_gate_short_circuits_act(load_service, mock_httpx):
    main = load_service("orchestrator")
    main.counters.update({"sense": 0, "decide": 0, "act": 0})
    main.dispatch_log.clear()

    mock_httpx(main, [
        ("POST", "/api/obms/analyze-topology", 200, _sense_response()),
        ("POST", "/api/rsfs/evaluate", 200, {"gate": "FAIL", "C": 30.0}),
    ])

    r = await _dispatch(main, target_agent_id="scout-1")
    assert r.status_code == 200
    body = r.json()
    assert body["gate"] == "FAIL"
    assert body["superpowers"]["act"] is None
    assert main.counters["sense"] == 1
    assert main.counters["decide"] == 1
    assert main.counters["act"] == 0


async def test_dispatch_invalid_intensity_returns_422(load_service):
    main = load_service("orchestrator")
    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.post(
            "/api/orchestrator/dispatch",
            json={"task_id": "t-1", "signal_type": "visual", "intensity": -1, "priority": 5},
        )
    assert r.status_code == 422


async def test_dispatch_falls_back_when_rsfs_offline(load_service, mock_httpx):
    main = load_service("orchestrator")
    main.counters.update({"sense": 0, "decide": 0, "act": 0})
    main.dispatch_log.clear()

    mock_httpx(main, [
        ("POST", "/api/obms/analyze-topology", 200, _sense_response()),
        ("POST", "/api/rsfs/evaluate", 503, {"detail": "down"}),
        ("POST", "/api/swarm/assign", 200, _swarm_response()),
    ])

    r = await _dispatch(main, target_agent_id="scout-1")
    assert r.status_code == 200
    body = r.json()
    assert body["gate"] in {"PASS", "HOLD"}
    assert main.counters["sense"] == 1
    assert main.counters["decide"] == 1


async def test_state_endpoint_reports_counters(load_service, mock_httpx):
    main = load_service("orchestrator")
    main.counters.update({"sense": 3, "decide": 2, "act": 1})
    main.dispatch_log.clear()
    main.dispatch_log.append({"dispatch_id": "x", "task_id": "t", "gate": "PASS", "act": None, "timestamp": 0.0})

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.get("/api/orchestrator/state")
    assert r.status_code == 200
    body = r.json()
    assert body["counters"] == {"sense": 3, "decide": 2, "act": 1}
    assert body["dispatch_count"] == 1
