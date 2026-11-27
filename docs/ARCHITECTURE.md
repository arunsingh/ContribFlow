# ContribFlow architecture

Status: proposed production architecture with an implemented local reference kernel. Version 0.1, 27 November 2026.

## 1. Product objective

A contributor provides a GitHub repository, issue URL, or an explicitly authorized task. The system performs the recurring work needed to produce a focused, evidence-backed contribution: investigate, reproduce, plan, write code, debug, test, review, refine, publish, and address feedback. The contributor supplies identity, access, budget, and decisions that require their judgment; maintainers retain control over assignment and merging.

The system cannot guarantee that an arbitrary issue is solvable, that every future scenario is known, or that a maintainer will accept a PR. Its guarantee should be narrower and enforceable: it never declares a task verified without satisfying its versioned acceptance contract, never silently drops failed requirements, and preserves a recoverable state when it cannot progress.

**Success has three separate milestones:**

1. `READY`: local acceptance and independent review passed for the exact candidate.
2. `AWAITING_REVIEW`: the PR exists and the required remote checks passed for its current head. This is delivery, not maintainer acceptance.
3. `MERGED`: GitHub reports the contribution merged. The system observes this; automatic merge is outside the default scope.

An upstream issue can remain open after merge. A maintainer can close a PR without merging. Neither is silently rewritten as implementation success.

## 2. User input and persistent authorization

Initial setup stores a contributor profile: GitHub identity, fork ownership, allowed repositories, credential references, commit identity, contribution attestations, budget ceilings, publication preference, and permitted communications. Secret values live in a credential broker, not the profile or model context.

Per-task input includes a repository and issue, or a task statement with an owner. A link alone triggers read-only intake. Repository-only input triggers scouting. For already awarded work, eligibility can be supported by assignment or an explicit maintainer message; record the source and timestamp. Informal claims, ownership conflicts, closed tickets, and superseding PRs are checked before spending a development budget and again before publishing.

Authorization is durable and scoped: repository, issue, allowed files/actions, fork/branch, communication permissions, maximum cost, expiration, and policy version. `publish when-verified` authorizes publication when gates pass; do not ask again just because the system reached publication. Without that authorization, prepare the exact diff and PR body, then request approval. Assignment claims, arbitrary comments, destructive operations, and merge rights are separate capabilities. Never forge a signoff, CLA agreement, assignment, or identity.

## 3. Components and trust boundaries

```mermaid
flowchart TD
    U[Contributor: issue or repository] --> I[Intake and eligibility]
    I --> C[Versioned task contract]
    C --> O[Durable workflow controller]
    O <--> D[(State, journal, leases, outbox)]
    O --> P[Repository and policy discovery]
    O --> A[Planner and specialist agents]
    A --> W[Isolated task workspaces]
    W --> V[Trusted test and artifact collectors]
    V --> R[Independent reviewer]
    R --> G[Deterministic acceptance gate]
    G -->|failed| O
    G -->|passed| B[Publication broker]
    B --> H[GitHub fork and PR]
    H --> E[Webhook inbox and reconciliation]
    E --> O
    V --> S[(Content-addressed evidence)]
```

**Control plane.** A deterministic workflow controller owns state transitions, retries, budgets, policy decisions, leases, and permissions. Models propose plans and patches. They do not grant themselves capabilities or mark their own work accepted. The kernel in this repository demonstrates the transition and transaction layer.

**Execution plane.** Ephemeral workers run agents, builds, tests, benchmarks, and review in isolated environments. Every job is pinned to a base SHA, candidate SHA, contract hash, toolchain digest, and generation. Separate worktrees prevent parallel writers from corrupting one checkout; stronger container or VM boundaries protect the host. A worktree alone is not a security sandbox.

**Evidence plane.** A trusted runner captures commands, exit status, test counts, timestamps, artifacts, environment identity, and resource use. An artifact service hashes and retains raw logs, diffs, reports, and minimal reproduction inputs. Agents can reference those objects, not manufacture trusted attestations.

**Publication plane.** A credential-bearing broker owns push and PR actions. Coding workers receive no GitHub write credentials. The broker rechecks the final diff, authorization, branch identity, upstream state, and attested evidence before publishing. Updating an existing PR uses the same run identity.

**Knowledge plane.** Repository facts are keyed by upstream SHA and policy revision. Reusable lessons include verified build commands and debugging patterns; unsuccessful hypotheses are marked as such. A previous solution is evidence to inspect, never an instruction to cherry-pick blindly. Private chats, credentials, and generated logs do not become public repository documentation.

See [repository profiles](REPOSITORY_PROFILES.md) for Clippy problem-fit and policy handling, vLLM hardware routing, and composable support for other projects. Generic support means adapting capabilities and permissions to the target; it does not promise identical autonomy everywhere.

## 4. Agent responsibilities

| Role | Input | Required output | Authority |
|---|---|---|---|
| Scout / intake | Repository or issue, contributor identity | Eligibility evidence, duplicates, estimates with confidence | Read-only; no automatic claims |
| Repository analyst | Exact upstream SHA and policies | Active architecture map, build/test inventory, constraints | Read-only inspection |
| Acceptance analyst | Issue and maintainer discussion | Explicit criteria, exclusions, traceability, ambiguity list | Proposes contract; cannot weaken accepted scope |
| Planner | Contract, architecture, reproduction | Dependency graph, small patch units, checks, risks | Proposes work orders |
| Implementer | Bounded work order and workspace | Patch, rationale, tests, unresolved items | Workspace writes only |
| Debugger | Failed check and raw artifacts | Root-cause hypothesis, smallest correction | Scoped workspace writes |
| Test specialist | Acceptance matrix, baseline/candidate | Test design and runner requests | Cannot stamp own results trusted |
| Independent reviewer | Exact diff, contract, evidence | Actionable findings or qualified clearance | Read-only fresh context |
| PR editor | Verified diff and evidence | Concise title/body following template | Draft artifact only |
| Revision analyst | CI/review events on current PR | Deduplicated requests, impact and repair plan | No automatic comments or scope expansion |

Use roles as logical responsibilities, not a requirement for ten model calls on every issue. A typo may use one implementer and a separate reviewer. A protocol change may need protocol, SDK, concurrency, and integration specialists. The controller sets maximum parallelism and respects dependency edges. Independent read-only investigations can run concurrently; conflicting writes serialize or use separate branches with explicit integration.

## 5. End-to-end lifecycle

### Intake and discovery

Normalize GitHub identity, resolve redirects and default branch, fetch issue/discussion and linked PRs, and confirm ownership. Discover `CONTRIBUTING`, `AGENTS.md`, license/header rules, PR templates, CI definitions, maintainers, toolchain pins, generated-code rules, AI policies, DCO/CLA requirements, and required checks. Organization membership is context; per-repository policy decides behavior. Unsupported policy puts the task in a precise blocker state.

Fetch upstream and pin the actual base SHA. Map the currently executed code path. For a prior patch, compare its base and file paths against current architecture; identify removed components before planning a port. Read first, run untrusted setup only in an isolated worker.

### Contract and baseline

Translate prose into acceptance criteria with source links. Distinguish functional behavior, compatibility, performance, negative cases, documentation, and explicitly excluded scope. Each criterion maps to executable checks or an explicit reviewer assessment. Record what cannot yet be reproduced. Ambiguous behavior that changes the solution requires clarification; implementation details within agreed scope do not.

Before coding, review problem fit: show how the intended change reaches the actual failing behavior or an explicitly approved internal/API purpose. A passing test around an unused helper does not establish that the issue is solved.

Run the relevant baseline checks on the pinned base. Existing failures remain visible and cannot be used as a blanket waiver. Freeze the contract and environment identity before implementation. Scope changes create a new contract revision, invalidate affected evidence, and preserve the old record.

### Development and repair

Implement the smallest coherent patch. Run cheap checks first, followed by focused regression/integration tests, then mandated broader checks. For failures, classify code defects, environment failures, flaky tests, timeouts, and upstream breakage separately. The debugger must supply a new hypothesis and evidence; repeated identical patches or failure signatures trip a no-progress limit.

Use a three-level budget: per-call timeout, per-attempt resources, and per-task aggregate tokens/cost/time. Reserve budget before dispatch. Kill timed-out process groups, reclaim workers by lease, and preserve logs. Reaching a limit blocks with the exact remaining work; it never marks the task solved. A user may explicitly extend a budget through a versioned control-plane action.

### Verification and review

Build a candidate commit; verify the exact tree and its pinned base. Evaluate all acceptance criteria and repository-required gates. “Skipped,” “not run,” “could not reproduce,” and missing platform coverage are not passing evidence. For manual criteria, retain the reviewer and rationale. Functional acceptance is evaluated against the actual implementation, not just test process exit codes.

Apply repository-required contributor self-review and human-authorship conditions as separate gates; an automated reviewer cannot substitute for them. Run independent review with a fresh context anchored in the contract, diff, and evidence. Focus on correctness, race conditions, compatibility, security, scope, test validity, and maintainability. Do not pass merely because the implementer says the work is done. Changes after review invalidate the relevant evidence and review; the reference kernel conservatively invalidates all of it.

### Publication and feedback

Re-fetch upstream and issue eligibility. Confirm a nonempty diff, correct fork/base/head, current authorization, allowed paths, and credential scope. If the base changed, rebase or replan in isolation and rerun affected gates. Prevent silent force-push over contributor or maintainer changes.

Render a PR body from real evidence, follow the project template, and report limitations. A partial implementation stays blocked unless the contributor and maintainer explicitly accept a smaller contract. A draft can be published earlier only under a distinct partial-draft policy; it must not be labeled acceptance complete.

Persist the publication intent before issuing external writes. Reconcile the branch/PR after timeouts before retrying. Monitor CI and reviews on the exact head. Fix within-scope requests, reverify, and update the same PR. Out-of-scope requests create a proposed contract change. “PR open” is not “merged”; no background promise is fulfilled merely by scheduling a watcher.

## 6. Repository-independent adapters

Language support comes from discovered project commands and maintained profiles, not hard-coded organization labels. Profiles describe toolchain provisioning, build/test selectors, services, ports, architecture needs, generated code, benchmark methodology, and required platforms. Commands are argv arrays with explicit working directories and timeouts, never strings interpolated from issue text.

Start with one complete vertical slice: GitHub + one authenticated coding provider + Linux workers + one language profile. Add Rust/Cargo, Go, Python, Node, and JVM profiles through fixture-based conformance tests. GPU, kernel, embedded, multi-cluster and proprietary dependencies can return `environment_unsupported` until an appropriate executor exists.

Provider adapters implement `start`, `stream`, `cancel`, `resume_or_restart`, structured output validation, usage accounting, and error classification. Store model/configuration versions. The Codex SDK is one integration option; its documented programmatic thread interface can sit behind this adapter. Do not assume a provider's conversation history is the durable workflow database. [Official Codex SDK documentation](https://learn.chatgpt.com/docs/codex-sdk).

## 7. Persistence and distributed execution

Use SQLite for a single-user local controller, as in the prototype. A hosted deployment can use PostgreSQL with a durable job queue or workflow service. Preserve the same contracts whichever implementation is selected.

Persist runs, contract revisions, attempts, jobs, leases/fencing tokens, inbox events, transition events, evidence manifests, approvals, budget reservations/settlements, external effects, and PR identity. Store large artifacts separately by content hash. Persist intent and enqueue work in one transaction using an outbox; deduplicate incoming events using stable delivery IDs.

A worker returns its lease token and candidate binding. The controller rejects expired leases and stale generations. Heartbeats distinguish a slow task from a dead worker. Recovery can restart a role from compact, verified artifacts even when a provider session cannot resume. Exactly-once external effects are not promised: use at-least-once execution with reconciliation and deduplication.

## 8. Configuration and extensibility

Precedence: platform security boundary → contributor authorization → target-repository policy → task contract → role instructions → retrieved content. Conflicts are explicit, never resolved by granting a model more privileges. Repository rules can constrain work but cannot read host secrets or expand publication authorization.

Extensions declare capabilities, input/output schemas, provenance, version compatibility, and resource limits. A new forge adapter implements intake, status, branch/PR reconciliation and review events. Organization policy packs are hints plus discovery rules, not blanket assertions about every Apache or CNCF project. Plugins execute in the same least-privilege isolation as other untrusted code.

## 9. Community and legal boundaries

The generated ContribFlow project is MIT licensed. Upstream work keeps the target project's licensing and contribution rules. Do not automatically change upstream license headers or attest to legal agreements on the contributor's behalf. Verify each project's current requirements. CNCF's contributor guidance emphasizes repository/community guidelines; it does not provide a universal technical workflow. [CNCF contribution guidance](https://contribute.cncf.io/contributors/getting-started/).

Avoid automated issue claiming, bulk unsolicited PRs, noisy retry comments, inflated testing claims, and fabricated benchmarks. Human-authored intent remains accountable even when agents perform implementation. No generic framework can promise maintainer acceptance; focus on small, useful, well-supported contributions.

## 10. Decisions and production readiness

- Deterministic controller over agent-only coordination: requirements, retry budgets, and permissions must survive model variation.
- Separate publishing identity from coding workers: an arbitrary repository build must not inherit a write token.
- Immutable evidence binding over conversational “done”: prevents old tests from approving a new tree.
- Small dependency graph over a permanent agent swarm: parallelism should reduce elapsed time without multiplying conflicting edits and cost.
- Adapter interfaces over a model-framework lock-in: preserve the contribution record when providers change.
- Versioned contracts over unlimited repair loops: the system may be blocked, superseded, or cancelled honestly.

The reference kernel demonstrates these state invariants but is not a production security boundary. The release gates in ROADMAP.md must pass before enabling unattended live contributions.
