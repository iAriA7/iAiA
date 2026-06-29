"""OBMS analyze + route tests — verify cortex-mapper integration + capsule shape."""

import httpx


def _topology():
    return {
        "cortical_layers": {},
        "owl_topology": {},
        "total_layers": 6,
        "total_owl_regions": 8,
    }


def _cortex_map_response(owl_region="owl-vision-l"):
    return {
        "map_id": "m1",
        "signal_id": "sig-1",
        "activations": [
            {"layer": "L2-external-granular", "role": "pattern_recognition", "activation": 0.95, "owl_region": owl_region},
            {"layer": "L1-molecular", "role": "input_gating", "activation": 0.30, "owl_region": "owl-instinct"},
        ],
        "dominant_layer": "L2-external-granular",
        "owl_pathway": ["L2-external-granular"],
        "timestamp": 0.0,
    }


async def test_analyze_returns_recommended_agents_for_each_signal_type(load_service, mock_httpx):
    main = load_service("obms")
    main._topology_cache = None

    cases = [
        ("visual", "owl-vision-l", ["scout", "validator"]),
        ("auditory", "owl-auditory-l", ["bridge", "router"]),
        ("motor", "owl-temporal", ["worker", "analyst"]),
        ("memory", "owl-memory", ["analyst", "validator"]),
        ("spatial", "owl-spatial", ["scout", "router"]),
    ]

    for signal_type, owl_region, expected_agents in cases:
        main._topology_cache = None
        mock_httpx(main, [
            ("GET", "/api/cortex/topology", 200, _topology()),
            ("POST", "/api/cortex/map", 200, _cortex_map_response(owl_region)),
        ])
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
            r = await client.post(
                "/api/obms/analyze-topology",
                json={"signal_id": f"sig-{signal_type}", "signal_type": signal_type, "intensity": 0.7},
            )

        assert r.status_code == 200, f"{signal_type}: {r.text}"
        body = r.json()
        assert body["dominant_owl_region"] == owl_region
        assert body["recommended_agents"] == expected_agents
        cap = body["capsule"]
        assert set(cap["payload_digest"].keys()) == {"sha256", "sha512", "sha3_256", "sha3_512"}
        assert cap["attestation"]["orcid"] == "0009-0001-9561-5483"
        assert cap["rsfs_gate"] == body["gate"]


async def test_route_signal_carries_task_id_into_capsule(load_service, mock_httpx):
    main = load_service("obms")
    main._topology_cache = None

    mock_httpx(main, [
        ("GET", "/api/cortex/topology", 200, _topology()),
        ("POST", "/api/cortex/map", 200, _cortex_map_response("owl-spatial")),
    ])

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.post(
            "/api/obms/route-signal",
            json={
                "task_id": "orchestrator-task-42",
                "signal_id": "sig-r",
                "signal_type": "spatial",
                "intensity": 0.6,
            },
        )

    assert r.status_code == 200
    body = r.json()
    assert body["capsule"]["task_id"] == "orchestrator-task-42"
    assert body["recommended_agents"] == ["scout", "router"]


async def test_analyze_propagates_cortex_failures_as_502(load_service, mock_httpx):
    main = load_service("obms")
    main._topology_cache = None

    mock_httpx(main, [
        ("GET", "/api/cortex/topology", 200, _topology()),
        ("POST", "/api/cortex/map", 500, {"detail": "broken"}),
    ])

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.post(
            "/api/obms/analyze-topology",
            json={"signal_id": "sig-x", "signal_type": "visual", "intensity": 0.5},
        )
    assert r.status_code == 502
