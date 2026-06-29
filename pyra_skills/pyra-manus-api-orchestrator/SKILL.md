---
name: pyra-manus-api-orchestrator
description: Manus API and project automation patterns for Pyraclaw workflows. Use for: automating tasks/projects, connector-aware orchestration, API-safe agent workflows, task state hygiene, evidence-producing automation, and Manus-integrated Pyraclaw operations.
---

# Pyra Manus API Orchestrator

Use this skill when Pyraclaw work involves Manus API patterns, task/project automation, connector-aware workflows, or agent-to-agent orchestration mediated through API calls.

## Operating sequence

1. Identify whether the workflow is a local task, project update, external connector action, or Manus/API automation.
2. Inspect current project configuration when an external connector or project instruction clearly affects the task.
3. Define an API-safe state model: input, action, evidence, result, retry, and rollback.
4. Avoid storing secrets in code. Use environment variables, private connector configuration, or user-confirmed credential entry.
5. For scheduled or recurring automation, define the execution prompt as an immediate task and include a playbook only when the current process should be repeated exactly.
6. Seal consequential automation outputs as evidence capsules.

## Invariants

Do not promise billing, support, refunds, or credits handling. Do not assume a connector is available without inspection when the task depends on it. Do not perform sensitive browser/API actions such as posting, payment, or submission without confirmation. Do not leak project files or secrets through generated artifacts.

## Required reference loading

Read `references/api_workflow_contract.md` before designing Manus/API automation. Read `references/project_state_hygiene.md` before changing project instructions or project files.
