# Implementation roadmap and release gates

The architecture is the deliverable; the included kernel is an executable reference, not a finished autonomous service. The phases below make the remaining engineering explicit. Effort depends on deployment, providers and repository support; no delivery-date estimate is implied.

## Phase 0 — architecture and reference kernel (included)

Deliverables: versioned task-contract concept, agent work orders, lifecycle/failure design, SQLite event journal, compare-and-swap transitions, evidence binding, bounded attempts, publication gate/outbox, offline demo, tests, MIT license and contribution docs.

Verification: local unit suite and offline demo. The included GitHub Actions workflow is prepared but has not run remotely. The local environment used Python 3.14; compatibility across the CI matrix is a proposed remote check, not a completed claim.

Limitations: no real code execution, authenticated events, artifact attestation, resource budgeting beyond attempt count, model calls, GitHub writes or background monitoring. The kernel's booleans are trusted adapter inputs. It must not be advertised as unattended production automation.

## Phase 1 — one complete local vertical slice

Implement GitHub read-only intake with pagination and assignment evidence; a versioned full task schema; policy discovery; one coding-provider adapter; one sandboxed language profile; trusted test/artifact collection; real scope and acceptance gates; and a contributor-owned fork publication broker. Add credential-free worker execution, budget reservations, timeouts and process cleanup. Keep manual final publication as the initial default while supporting explicit preauthorization.

Release gate: an end-to-end task in a disposable repository reproduces a failing regression on base, fixes it, runs independent verification and review, opens exactly one intended PR, and records its actual URL. Demonstrate that missing acceptance, stale evidence, out-of-scope changes and unavailable credentials prevent publication. Tests must include a lost PR-create response and a restart between intent and confirmation.

## Phase 2 — real contribution pilot

Use a small, explicitly authorized issue in a real upstream project whose policies permit the workflow. Verify current eligibility and contribution requirements. Have the contributor review the diff and evidence before the first live publication. Add structured maintainer-feedback intake, CI monitoring, same-PR repair and closure handling.

Release gate: documented evidence of real baseline/candidate checks, correct attribution and repository conventions, one PR without duplicate comments, and at least one successful bounded feedback cycle. A maintainer merge is useful validation but cannot be guaranteed or used as a fabricated release claim.

## Phase 3 — resilient unattended operation

Add authenticated inbox/outbox workers, leases and fencing, uncertain-effect reconciliation, cancellation reconciliation, budget/time ledgers, no-progress detection, contract revision and budget-extension events, service health, observability, artifact retention, backup/restore and audit export. Replace prototype trusted-input assumptions with enforced producer identity and verified artifact content. Define migrations and compatibility policy.

Release gate: kill each worker at every side-effect boundary; replay duplicate/out-of-order events; simulate rate limits, expired credentials and external branch edits. No stale candidate may pass, no unauthorized write may occur, and recovery must not duplicate the PR. Test a hard spending limit with concurrent workers.

## Phase 4 — multiple repositories, profiles and providers

Add Rust, Go, Python, Node and JVM conformance fixtures as needed, multiple OS/architecture executors, monorepo affected-test selection, services/integration environments, alternative provider adapters, and forge adapters if requested. Organization policy packs must always defer to current per-repository requirements. Add dependency and supply-chain checks for the framework itself.

Release gate: a published support matrix distinguishing tested, experimental and unsupported configurations. Every supported adapter passes the same failure and authorization suite. No “works with any repository” claim without a documented unsupported-environment path.

## Phase 5 — hosted/team edition, if justified

Introduce tenant-scoped credentials and storage, Postgres/queue orchestration, per-user quotas, organization access control, dashboards, audit retention, plugin capability manifests and sandbox hardening. Keep the local open-source path usable without a hosted account.

Release gate: cross-tenant isolation tests, security review, load/recovery testing, migration/rollback rehearsal, operational SLOs and incident response ownership.

## Public release checklist

- Pick the final name and check package/repository naming availability.
- Public source repository: [arunsingh/ContribFlow](https://github.com/arunsingh/ContribFlow).
- Review original-code ownership, MIT notice, dependency licenses and third-party notices.
- Keep example secrets, private logs, identities and chat transcripts out of the repository.
- Run the compatibility CI matrix and a clean-install test; replace action tags with reviewed immutable SHAs for release policy if desired.
- Configure repository security reporting, branch protection, issue templates and maintainer contacts.
- Tag a version, publish a changelog, and state the supported features and known limitations precisely.
- Do not claim Apache/CNCF endorsement or guaranteed issue resolution.

## Evaluation suite beyond unit tests

Maintain small fixture repositories with known tasks: a documentation fix, an API compatibility change, a concurrency bug, a multi-package refactor, a flaky baseline, an unsupported environment, and an intentionally malicious repository instruction. Measure acceptance accuracy and false-success rates, not only task completion. Include the Iggy-style stale-architecture case as a regression fixture once a minimal reproducible fixture can be authored without copying private data.
