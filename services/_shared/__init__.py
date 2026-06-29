"""PyraClaw shared service primitives — auth, rate limit, structured logs.

Every service mounts these via harden(app). Defaults are open (no breakage
for dev), explicit via env vars in production:

  PYRACLAW_API_KEYS         — comma-separated bearer tokens
  PYRACLAW_RATE_LIMIT_RPS   — per-IP requests/sec (default: off)
  PYRACLAW_RATE_LIMIT_BURST — burst budget (default: 2 * RPS)
  PYRACLAW_ALLOWED_ORIGINS  — comma-separated CORS origins
  PYRACLAW_OPEN_PATHS       — path prefixes that bypass auth
"""
from .middleware import harden, APIKeyAuth, TokenBucketLimiter, log_request

__all__ = ["harden", "APIKeyAuth", "TokenBucketLimiter", "log_request"]
