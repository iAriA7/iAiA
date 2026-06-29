"""OBMS topology cache tests — fetched once from cortex-mapper, served from /owl-brain."""

import httpx


def _topology_payload():
    return {
        "cortical_layers": {
            "L1-molecular": {"depth": 1, "role": "input_gating", "owl_region": "owl-instinct"},
            "L2-external-granular": {"depth": 2, "role": "pattern_recognition", "owl_region": "owl-vision-l"},
        },
        "owl_topology": {
            "owl-vision-l": ["L2-external-granular"],
            "owl-instinct": ["L1-molecular"],
        },
        "total_layers": 2,
        "total_owl_regions": 2,
    }


async def test_owl_brain_populates_cache_from_cortex(load_service, mock_httpx):
    main = load_service("obms")
    main._topology_cache = None

    mock_httpx(main, [
        ("GET", "/api/cortex/topology", 200, _topology_payload()),
    ])

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.get("/api/obms/owl-brain")

    assert r.status_code == 200
    body = r.json()
    assert body["total_owl_regions"] == 2
    assert body["region_role_map"] == main.OWL_REGION_TO_ROLES
    assert body["cache_state"] == "populated"
    assert main._topology_cache is not None


async def test_owl_brain_503_when_cortex_unreachable(load_service, mock_httpx):
    main = load_service("obms")
    main._topology_cache = None

    mock_httpx(main, [
        ("GET", "/api/cortex/topology", 503, {"detail": "down"}),
    ])

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.get("/api/obms/owl-brain")

    assert r.status_code == 503
    assert main._topology_cache is None


async def test_health_reports_cache_state(load_service):
    main = load_service("obms")
    main._topology_cache = None

    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        r = await client.get("/health")

    assert r.status_code == 200
    body = r.json()
    assert body["service"] == "obms"
    assert body["cache_state"] == "cold"
