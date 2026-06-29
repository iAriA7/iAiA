# PyraClaw service image — service-agnostic.
# Pick which service to build with --build-arg SERVICE=<name>; compose passes it.
# Patent: PCT/EP2025/080977 | ORCID: 0009-0001-9561-5483

FROM python:3.11-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --target=/deps -r requirements.txt

FROM python:3.11-slim

# Caller picks the service. Compose passes this via build.args.
ARG SERVICE
ARG SERVICE_PORT=8000
RUN test -n "${SERVICE}" || (echo "ERROR: --build-arg SERVICE=<name> is required" >&2 && exit 1)

# System packages + non-root user (rarely changes — high in the layer order for cache reuse).
RUN groupadd -r pyraclaw && useradd -r -g pyraclaw pyraclaw \
    && apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python deps (changes only when requirements.txt changes).
COPY --from=builder /deps /usr/local/lib/python3.11/site-packages

# Shared QDP/RSFS helpers — every service does `from services._shared.seal import ...`.
COPY --chown=pyraclaw:pyraclaw services/_shared /app/services/_shared

# The chosen service's source becomes /app/src so uvicorn finds main:app.
COPY --chown=pyraclaw:pyraclaw services/${SERVICE}/src /app/src

USER pyraclaw

# /app for `from services._shared.seal import ...`, /app/src for `main:app`.
ENV PYTHONPATH=/app:/app/src \
    PORT=${SERVICE_PORT} \
    PYTHONUNBUFFERED=1 \
    SERVICE=${SERVICE}

EXPOSE ${SERVICE_PORT}

HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:${PORT}/health || exit 1

# sh -c so $PORT expands at start; exec so SIGTERM goes straight to uvicorn.
CMD ["sh", "-c", "exec python -m uvicorn main:app --host 0.0.0.0 --port ${PORT} --workers 2"]
