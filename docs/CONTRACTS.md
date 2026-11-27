# Contracts and interfaces

## Trust model

The prototype exposes a trusted-controller event API. Its validators check consistency and completeness; they do not authenticate the producer, fetch GitHub, check a real tree, or verify an artifact's bytes. A model can fabricate the fields if it is given direct access. Therefore **never expose `Store.apply` or the CLI event command to untrusted agents in a live deployment**.

Production flow: agent proposal → schema validator → permission broker → execution service → signed evidence manifest → deterministic gate → controller event. Only the controller's authenticated adapter can attest eligibility, scope, test completion, review identity, and publication. Artifact references must resolve to immutable stored bytes and match their hashes.

## Minimal implemented TaskContract v1

See `examples/iggy-3470.json` for an executable example. The kernel validates these fields:

| Field | Meaning |
|---|---|
| `schema_version` | Exactly 1 |
| `repository` | GitHub owner/repository slug |
| `issue` | Positive issue number |
| `base_branch` | Explicit upstream target |
| `max_attempts` | Positive total implementation-attempt limit |
| `publish_mode` | `manual` or `authorized` |
| `required_checks` | Unique check IDs; none can be silently skipped |
| `automation_mode` | Optional `assisted` (default) or `advisory`; advisory prevents coding dispatch |
| `publication_requirements` | Optional unique IDs requiring candidate-bound trusted attestations |
| `acceptance` | Unique criteria with descriptions and nonempty references to required checks |

Other example fields document context but are not enforced by this kernel. Production validation must enforce a complete versioned JSON Schema, reject unknown security-relevant fields, and canonicalize GitHub identities. The reference hash covers the whole supplied contract, including contextual fields.

The immutable evidence binding is:

```json
{
  "contract_hash": "sha256-of-canonical-contract",
  "generation": 3,
  "base_sha": "full-upstream-commit",
  "head_sha": "full-candidate-commit"
}
```

The prototype accepts opaque SHA and artifact identifiers for offline simulation. Production rejects abbreviated/invalid commit IDs, validates object existence, resolves artifacts by digest, and records the candidate tree and environment digest as well. Hashing an untrusted statement alone does not make it true.

The `attest` event in `READY` records a known publication requirement, actor, evidence artifact and exact binding. Missing requirements block `publish` even when publication is preauthorized. Production must authenticate the actor and verify the attested activity; a model must not certify that a human reviewed code. Candidate/base changes invalidate attestations.

## Expanded production TaskContract

Add stable repository/issue IDs, canonical URL, task statement, contributor identity, assignee/award evidence, issue revision, acceptance-source references, explicit exclusions, allowed/forbidden paths, target branch/base SHA, required platforms, project-policy digest, test plan, environment image/toolchain digests, publication scope, identity/attestation references, budget ceilings, ambiguity dispositions, and contract approver when required.

Contract revisions are immutable. A changed requirement creates revision N+1 with a parent hash and change rationale. A new run or audited migration links the old evidence; it does not overwrite history. A baseline exception is not an acceptance waiver. Explicitly track any agreed waiver and whether it permits publication; otherwise the gate fails closed.

## Agent work order

```json
{
  "schema_version": 1,
  "run_id": "run-123",
  "job_id": "job-8",
  "role": "implementer",
  "contract_hash": "...",
  "base_sha": "...",
  "candidate_generation": 2,
  "lease_token": "controller-issued-fencing-token",
  "workspace_id": "isolated-worker-7",
  "objective": "Implement AC1 and AC2",
  "allowed_paths": ["core/protocol/**", "core/sdk/**"],
  "forbidden_paths": ["core/obsolete/**"],
  "input_artifacts": ["sha256:..."],
  "capabilities": ["workspace.read", "workspace.write", "runner.request"],
  "limits": {"wall_seconds": 1800, "max_output_tokens": 12000},
  "output_schema": "agent-result/v1"
}
```

Result: `status` (`completed`, `blocked`, `failed`), patch/tree reference, criteria addressed, requested checks, hypotheses tested, unresolved findings, evidence references, usage, and next action. “Completed” means the role finished its work order, not that the contribution is accepted. No agent result can directly trigger publication.

## Check and evidence manifest

A trusted check record includes:

- Run, job, attempt, lease, contract and candidate binding.
- Command as argv, working directory, sanitized environment digest, toolchain/container digest.
- Start/end time, timeout/cancellation status, exit code, signal, test count and selection.
- Baseline result and candidate result stored separately.
- Stdout/stderr and structured result artifacts with SHA-256 hashes.
- Acceptance IDs evaluated, test expectations and explicit verdicts.
- Runner identity, attestation signature and artifact retention classification.

A successful command is insufficient if it collected zero tests, ran in the wrong checkout, used stale output, or failed to test the required behavior. A manual criterion needs an identified reviewer and rationale; it is never represented as a fake executed test. Production supports typed evidence kinds (`test`, `static_analysis`, `benchmark`, `manual_review`) with distinct validation.

The reference `verify` event uses one simplified map of passing check attestations plus the complete sorted criterion-ID list. It requires all entries and matching binding, but leaves semantic verification to a trusted producer.

## Adapter interfaces

| Adapter | Operations | Required conformance tests |
|---|---|---|
| Forge | resolve repo, fetch issue/discussion/policy, inspect assignments/PRs, read branch, push via broker, ensure PR, inspect checks/reviews | Pagination, redirects, rate limits, permissions, lost responses, duplicate PR reconciliation, closed PR handling |
| Coding provider | start/stream/cancel/resume-or-restart, schema-constrained result, usage | Timeouts, malformed output, truncated streams, usage reconciliation, lost session |
| Workspace | provision pinned checkout, fork worktree, snapshot diff/tree, terminate, clean up | Path escape, symlink escape, process cleanup, changed checkout, no host credentials |
| Runner | execute approved argv in sandbox, capture result, attest artifacts | Wrong SHA, zero tests, timeout, log truncation, source mutation, missing platform |
| Reviewer | inspect exact artifacts in read-only context, return structured findings | Stale diff, missing evidence, blocking finding, author/reviewer separation |
| Artifact store | put/get by digest, verify, authorize, redact/export, expire | Corruption, cross-run access, traversal, stale reference, retention |
| Budget ledger | reserve, settle, release, reconcile | Concurrent overspend, crash after reservation, unknown final usage |
| Publisher | lease, preflight, reconcile branch/PR, execute intent, confirm | Duplicate dispatch, ambiguous timeout, cancellation race, remote-head change |

Provider integration should pin a tested SDK version and select a model through configuration; do not hard-code “latest.” The architecture deliberately contains no unverified SDK calls or paid model execution.

## Publication payload

Persist repository ID and canonical slug, issue ID, upstream base/ref, fork owner/repo, branch, expected remote head, candidate SHA/tree, existing PR ID when present, final title/body artifact hashes, draft/ready mode, authorization reference, evidence bundle hash, and stable effect key. Store a before/after remote observation for each attempt.

PR body template:

```text
<Concrete problem and behavior after this change.>

<Why this approach fits the active architecture, if needed.>

Validation:
- <Exact focused checks actually run and their outcome>
- <Required checks not run and why, when publication policy permits this>

<Compatibility, limitations, and issue reference as the project expects.>
```

Do not copy internal plans, private conversations, agent logs, or long benchmark narratives into upstream repositories. A reproducible benchmark result may be linked if requested and relevant.
