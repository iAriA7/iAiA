# Persistent Computing and Manus/API Integration

The `pyra_skills` layer integrates durable-computing and Manus/API patterns as **planning contracts**, not automatic provisioning behavior. This keeps Pyraclaw construction safe while allowing `pyraclaw_max` to route work through the proper pyramid layer.

| Pattern | Integration point | Safety rule |
|---|---|---|
| Temporary sandbox work | `PersistentRuntimePlanner` returns `sandbox_ephemeral` | Do not claim durability or uptime. |
| Static UI | `web_static_app` plan | Do not include server-side secrets. |
| Auth/database app | `web_db_user_app` plan | Use least privilege and evidence capsule for schema-affecting changes. |
| Docker/VM/background service | `persistent_vm_or_docker_service` plan | Require explicit confirmation before live provisioning. |
| GPU / Power House substrate | `persistent_gpu_substrate` plan plus `P33BondContract` | No live hardware claim without observed heartbeat and result evidence. |
| Manus/API automation | `ManusAPIOrchestrationPlanner` | Inspect connector availability when needed and request confirmation for external side effects. |

`pyra_33` receives substrate and heartbeat work, `pyra_101` receives workflow orchestration, and `pyra_202` receives protected architecture, release, compliance, and self-evolution changes. QEDO and RSFS remain mandatory gates for consequential actions.
