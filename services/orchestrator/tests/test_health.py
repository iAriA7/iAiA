"""Health endpoint smoke test for the orchestrator."""

import httpx


async def test_health_returns_200_and_downstream_dict(load_service, mock_httpx):
    main = load_service("orchestrator")
    # Make every downstream /health 200 OK.
    mock_httpx(main, [
        ("GET", "/health", 200, {"status": "healthy"}),
    ])

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.get("/health")

    assert r.status_code == 200
    body = r.json()
    assert body["service"] == "orchestrator"
    assert body["status"] == "healthy"
    assert set(body["downstream"].keys()) == {"obms", "rsfs", "swarm"}
    assert all(body["downstream"].values())


async def test_superpowers_endpoint_lists_three(load_service):
    main = load_service("orchestrator")
    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.get("/api/orchestrator/superpowers")

    assert r.status_code == 200
    body = r.json()
    assert body["pyra3in1"] is True
    assert set(body["superpowers"].keys()) == {"sense", "decide", "act"}
