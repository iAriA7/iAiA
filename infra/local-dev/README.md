# Local-dev infra notes

## Docker compose

The root `Dockerfile` is service-agnostic and takes a `SERVICE` build-arg.
The `docker-compose.pyraclaw-gpu.yml` file passes the right value per
service (e.g. `args.SERVICE: orchestrator`, `args.SERVICE_PORT: "8002"`),
so every backend service builds from one Dockerfile without a
per-service-Dockerfile-that-doesn't-exist pattern.

Build and start one service:

```bash
docker compose -f docker-compose.pyraclaw-gpu.yml up -d --build orchestrator
curl localhost:8002/health
```

Build and start the iAiA dispatch chain end-to-end:

```bash
docker compose -f docker-compose.pyraclaw-gpu.yml up -d --build \
    cortex-mapper rsfs-core swarm-manager obms orchestrator
```

## kind + Docker Desktop registry mirror

Docker Desktop ships a pull-through registry mirror at
`docker/desktop-containerd-registry-mirror:v0.0.2`. It runs as a container
named `kind-registry-mirror` and joins kind's network automatically. On
this workstation the running container ID was `e8408dd84717` — the ID
changes per restart, the image tag is the stable identifier.

Verify the mirror is up:

```bash
docker ps --filter ancestor=docker/desktop-containerd-registry-mirror:v0.0.2
```

Expected: one running container. If empty, restart Docker Desktop
(Settings -> Kubernetes -> Reset cluster usually re-creates it).

Create the local pyraclaw cluster:

```bash
kind create cluster --name pyraclaw --config infra/local-dev/kind-cluster.yaml
kubectl cluster-info --context kind-pyraclaw
```

The `containerdConfigPatches` block in the kind config wires `docker.io`
and `ghcr.io` to go through the mirror. Subsequent image pulls inside the
cluster cache via the mirror instead of round-tripping to the public
registry, which avoids Docker Hub rate-limit failures during noisy
rebuild loops.

## Local Anvil + ERC-7007 verifier

See `contracts/README.md` (on branch `claude/erc7007-capsule-verifier`).
`infra/local-dev/anvil-accounts.json` records the publicly-known Anvil
default addresses + the deterministic CREATE slots for the three demo
contracts. Addresses only — no private keys. Anvil's defaults are public
via Hardhat documentation; never commit a real private key here.
