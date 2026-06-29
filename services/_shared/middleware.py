"""Hardening middleware: API-key auth + per-IP token-bucket rate limit +
structured request logging + strict CORS. For FastAPI / Starlette."""
import json
import os
import secrets
import sys
import time
from collections import defaultdict
from typing import Iterable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


def log_request(event: dict) -> None:
    """One JSON line per event to stdout. Operators tail it."""
    event.setdefault("ts", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    sys.stdout.write(json.dumps(event, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def _split_env(name: str) -> list:
    raw = os.environ.get(name, "").strip()
    return [x.strip() for x in raw.split(",") if x.strip()]


class APIKeyAuth(BaseHTTPMiddleware):
    """Bearer-token auth. Active iff PYRACLAW_API_KEYS is set.
    /health, /metrics, /docs, /openapi.json, /redoc bypass by default."""
    DEFAULT_OPEN = ("/health", "/metrics", "/docs", "/openapi.json", "/redoc")

    def __init__(self, app, service_name: str):
        super().__init__(app)
        self.service = service_name
        self.keys = tuple(_split_env("PYRACLAW_API_KEYS"))
        open_env = _split_env("PYRACLAW_OPEN_PATHS")
        self.open_paths = tuple(open_env) if open_env else self.DEFAULT_OPEN

    def _is_open(self, path: str) -> bool:
        return any(path == p or path.startswith(p + "/") for p in self.open_paths)

    async def dispatch(self, request: Request, call_next):
        if not self.keys or self._is_open(request.url.path):
            return await call_next(request)
        provided = ""
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            provided = auth[7:].strip()
        elif "x-api-key" in request.headers:
            provided = request.headers["x-api-key"].strip()
        if not provided or not any(secrets.compare_digest(provided, k) for k in self.keys):
            log_request({
                "service": self.service, "event": "auth_denied",
                "path": request.url.path,
                "ip": request.client.host if request.client else "?",
                "reason": "missing" if not provided else "key_mismatch",
            })
            return JSONResponse(
                {"detail": "unauthorized - supply Bearer or X-API-Key header"},
                status_code=401, headers={"WWW-Authenticate": "Bearer"})
        return await call_next(request)


class TokenBucketLimiter(BaseHTTPMiddleware):
    """Per-IP token-bucket. Active iff PYRACLAW_RATE_LIMIT_RPS > 0.
    Same open-path bypass as APIKeyAuth (so health checks survive load)."""
    DEFAULT_OPEN = APIKeyAuth.DEFAULT_OPEN

    def __init__(self, app, service_name: str):
        super().__init__(app)
        self.service = service_name
        try:
            self.rps = float(os.environ.get("PYRACLAW_RATE_LIMIT_RPS", "0"))
        except ValueError:
            self.rps = 0.0
        try:
            self.burst = float(os.environ.get(
                "PYRACLAW_RATE_LIMIT_BURST", str(max(1.0, self.rps * 2))))
        except ValueError:
            self.burst = max(1.0, self.rps * 2)
        open_env = _split_env("PYRACLAW_OPEN_PATHS")
        self.open_paths = tuple(open_env) if open_env else self.DEFAULT_OPEN
        self._state = defaultdict(lambda: [self.burst, time.monotonic()])

    def _is_open(self, path: str) -> bool:
        return any(path == p or path.startswith(p + "/") for p in self.open_paths)

    def _take(self, ip: str):
        st = self._state[ip]
        now = time.monotonic()
        elapsed = now - st[1]
        st[0] = min(self.burst, st[0] + elapsed * self.rps)
        st[1] = now
        if st[0] >= 1.0:
            st[0] -= 1.0
            return True, st[0]
        return False, st[0]

    async def dispatch(self, request: Request, call_next):
        if self.rps <= 0 or self._is_open(request.url.path):
            return await call_next(request)
        ip = request.client.host if request.client else "?"
        allowed, remaining = self._take(ip)
        if not allowed:
            log_request({
                "service": self.service, "event": "rate_limited",
                "ip": ip, "path": request.url.path,
                "tokens_remaining": round(remaining, 2)})
            retry_after = max(1, int(1.0 / max(self.rps, 0.001)))
            return JSONResponse(
                {"detail": "rate limit exceeded"},
                status_code=429,
                headers={"Retry-After": str(retry_after),
                         "X-RateLimit-Limit": str(int(self.rps)),
                         "X-RateLimit-Remaining": "0"})
        response: Response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(int(self.rps))
        response.headers["X-RateLimit-Remaining"] = str(int(remaining))
        return response


class RequestLogger(BaseHTTPMiddleware):
    def __init__(self, app, service_name: str):
        super().__init__(app)
        self.service = service_name

    async def dispatch(self, request: Request, call_next):
        started = time.monotonic()
        try:
            response: Response = await call_next(request)
            log_request({
                "service": self.service, "event": "request",
                "method": request.method, "path": request.url.path,
                "status": response.status_code,
                "dur_ms": round((time.monotonic() - started) * 1000, 1),
                "ip": request.client.host if request.client else "?"})
            return response
        except Exception as e:
            log_request({
                "service": self.service, "event": "request_error",
                "method": request.method, "path": request.url.path,
                "error": repr(e),
                "dur_ms": round((time.monotonic() - started) * 1000, 1)})
            raise


def harden(app, service_name: str, allowed_origins=None):
    """Wrap a FastAPI app with the PyraClaw middleware stack.
    Order: CORS outermost, then logger, rate limit, auth (innermost)."""
    origins = list(allowed_origins) if allowed_origins is not None \
        else _split_env("PYRACLAW_ALLOWED_ORIGINS")
    if origins:
        app.add_middleware(
            CORSMiddleware, allow_origins=origins,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["authorization", "content-type", "x-api-key"],
            allow_credentials=False, max_age=600)
    app.add_middleware(RequestLogger, service_name=service_name)
    app.add_middleware(TokenBucketLimiter, service_name=service_name)
    app.add_middleware(APIKeyAuth, service_name=service_name)
    return app
