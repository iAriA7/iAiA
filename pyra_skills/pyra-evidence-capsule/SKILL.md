---
name: pyra-evidence-capsule
description: QDP/Q-EJMF evidence capsule generation and validation for Pyraclaw artifacts. Use for: deterministic manifests, file hashing, candidate evidence records, stage-gate proof, audit trails, and anti-tamper documentation.
---

# Pyra Evidence Capsule

Use this skill whenever a Pyraclaw task produces or validates evidence for code, documentation, runtime jobs, releases, or public claims.

## Operating sequence

1. Identify the artifact boundary: files, directories, runtime logs, decision records, or generated documents.
2. Inventory files deterministically and exclude generated seal files from self-hashing.
3. Hash artifacts with at least four layers or use the repository’s stricter current QDP/Q-EJMF method.
4. Record stage gate, verdict status, source paths, timestamp, operator context, and explicit non-finality fields for DOI and transaction anchors when absent.
5. Write a capsule JSON and a human-readable summary when useful.
6. Verify the capsule before treating it as evidence.

## Invariants

Do not fabricate DOI, transaction hash, final lock, live chain anchor, or authoritative verdict. Candidate evidence remains candidate evidence. Do not include secrets or private tokens in manifests. If sensitive paths are present, summarize safely rather than exposing secret values.

## Required reference loading

Read `references/evidence_capsule_schema.md` when building capsules. Read `references/anti_fabrication_rules.md` when validating claims.
