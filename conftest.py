"""Pytest root conftest — service loader + httpx mock helpers.

Each service ships as services/<name>/src/main.py with no package __init__
(so the production Docker COPY stays flat). Tests load each main.py through
importlib so the `main` symbol doesn't collide across services.
"""

import importlib.util
import sys
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return ROOT


@pytest.fixture
def load_service():
    def _load(name: str):
        path = ROOT / "services" / name / "src" / "main.py"
        spec = importlib.util.spec_from_file_location(
            f"{name.replace('-', '_')}_main_{id(path)}", path
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    return _load


@pytest.fixture
def mock_httpx(monkeypatch):
    """Patch a service module's `_new_client` factory so downstream HTTP is mocked.

    The service exposes `_new_client() -> httpx.AsyncClient`; we replace it with
    a factory that returns an AsyncClient backed by an httpx.MockTransport. This
    leaves the test-side `httpx.AsyncClient(transport=ASGITransport(...))`
    untouched.

    Usage:
        mock_httpx(orch_main, [
            ("POST", "/api/obms/analyze-topology", 200, {...}),
            ("POST", "/api/rsfs/evaluate", 200, {"gate": "PASS"}),
        ])
    """

    def _install(module, routes):
        def handler(request: httpx.Request) -> httpx.Response:
            for method, url_sub, status, body in routes:
                if request.method == method and url_sub in str(request.url):
                    return httpx.Response(status, json=body)
            return httpx.Response(404, json={"detail": f"unmocked {request.method} {request.url}"})

        def factory():
            return httpx.AsyncClient(transport=httpx.MockTransport(handler), timeout=10.0)

        monkeypatch.setattr(module, "_new_client", factory)

    return _install
