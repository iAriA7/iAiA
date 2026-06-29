---
name: pyra-persistent-runtime
description: Persistent computing selection and safety planning for Pyraclaw durable services. Use for: deciding between sandbox, web app, Cloudflare Worker/Durable Object, Docker, VM, GPU substrate, background jobs, and durable operator runtimes.
---

# Pyra Persistent Runtime

Use this skill when Pyraclaw work needs a durable service, background job, Docker/VM environment, GPU substrate, Cloudflare edge agent, or reusable runtime beyond the temporary sandbox.

## Operating sequence

1. Classify runtime need: temporary sandbox, static web surface, database-backed web app, edge agent, Docker service, persistent VM, or GPU substrate.
2. Identify persistence requirements: state, secrets, networking, uptime, compute, storage, compliance, and rollback.
3. Apply p_33 preflight if the runtime touches Power House or GPU dispatch.
4. Use the least privileged deployment model that satisfies the requirement.
5. Require explicit user confirmation before provisioning, publishing, posting, exposing secrets, or starting long-lived external services.
6. Generate an evidence capsule for the deployment plan and any executed deployment.

## Invariants

Do not treat the sandbox as durable infrastructure. Do not run untrusted services persistently. Do not expose ports or deploy live systems without user confirmation. Do not store secrets in repository files. Do not claim hardware integration unless verified by observed environment and logs.

## Required reference loading

Read `references/runtime_decision_tree.md` when choosing an environment. Read `references/deployment_preflight.md` before live runtime work.
