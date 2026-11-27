# Lifecycle, recovery, and operating model

## Reference state machine

```mermaid
stateDiagram-v2
    [*] --> INTAKE
    INTAKE --> PLANNING: eligible discovery
    PLANNING --> IMPLEMENTING: baseline and frozen contract
    IMPLEMENTING --> VERIFYING: nonempty scoped candidate
    VERIFYING --> REVIEWING: all required evidence passes
    REVIEWING --> READY: independent review clear
    READY --> PUBLISHING: authorized and fresh
    PUBLISHING --> PR_OPEN: reconciled confirmation
    PR_OPEN --> AWAITING_REVIEW: required CI passes
    AWAITING_REVIEW --> MERGED: observed merge
    PR_OPEN --> CLOSED: observed closure
    AWAITING_REVIEW --> CLOSED: observed closure
    VERIFYING --> IMPLEMENTING: repair within budget
    REVIEWING --> IMPLEMENTING: repair within budget
    PR_OPEN --> IMPLEMENTING: CI or review repair
    AWAITING_REVIEW --> IMPLEMENTING: maintainer revision
    IMPLEMENTING --> BLOCKED: external blocker
    VERIFYING --> BLOCKED: attempts exhausted
    BLOCKED --> PLANNING: rediscovery after blocker resolved
    READY --> PLANNING: upstream base changed
```

The code is the authoritative definition of supported prototype transitions. `PAUSED` saves its previous state; `resume` restores it. `CANCELLED`, `CLOSED`, and `MERGED` are terminal. Normal nonterminal states may be blocked or paused, except publication requires reconciliation before pausing or blocking. Cancellation during an in-flight publication also needs reconciliation; an external request may already have succeeded.

| Event | Gate | Result |
|---|---|---|
| `discover` | Open, eligible issue; supported policy; base SHA | `PLANNING` |
| `plan` | Matching contract, recorded baseline, remaining attempts | `IMPLEMENTING` |
| `candidate` | Nonempty diff, allowed scope, distinct candidate | `VERIFYING`; new generation |
| `verify` | Exact evidence binding, complete required checks and criteria | `REVIEWING` |
| `review` | Exact binding, independent clearance, artifact | `READY` |
| `approve` | Matching candidate and identified approver | Candidate-bound approval |
| `attest` | Known repository requirement, identified evidence, matching candidate | Candidate-bound attestation |
| `publish` | Matching candidate, fresh eligibility/base, authorization | `PUBLISHING` + atomic outbox intent |
| `published` | Correct repository PR URL and matching binding | `PR_OPEN`; outbox confirmation |
| `ci_passed` | Current binding and complete remote checks | `AWAITING_REVIEW` |
| `repair` | Failure reason and attempt availability | `IMPLEMENTING` or `BLOCKED` |
| `base_changed` | Actual new base outside an in-flight publication | `PLANNING`; evidence invalidated |
| `merged` / `closed` | Trusted observation from GitHub adapter | Terminal outcome |

The prototype assumes event producers are trusted. Fields such as `eligible`, `scope_ok`, `independent`, and `required_checks_complete` are adapter attestations, not security checks the prototype independently performs. Production adapters must derive them from authenticated observations.

## Failure and future-scenario matrix

These scenarios form the initial design envelope, not a claim to enumerate every possible future.

| Scenario | Detection | Required response and exit condition |
|---|---|---|
| Repository URL without issue | No concrete task | Scout and rank; await selection or apply explicit selection policy |
| Issue already assigned to someone else | API and discussion snapshot | Do not take ownership; require maintainer coordination |
| Award exists only in a comment | Contributor/maintainer identities and linked source | Record evidence; ambiguous authority becomes a blocker |
| Assignment revoked during development | Eligibility refresh | Preserve patch, stop publishing, notify contributor |
| Issue closed or superseded | Latest issue and linked PR state | Stop; record duplicate/superseded outcome; no competing PR |
| Ambiguous acceptance | Conflicting or missing requirements | Ask a precise question with proposed interpretation; continue independent discovery |
| Repository renamed/transferred | Canonical API identity differs | Re-resolve by stable repository ID; recheck authorization before writes |
| Repository archived/deleted | Read-only status or unavailable resource | Block; do not redirect writes to a guessed replacement |
| Branch renamed | Default/base branch changed | Replan against explicit new base; invalidate prior evidence |
| Upstream refactor removed old code | Architecture and path comparison | Port behavior into active code; do not restore obsolete trees |
| Base moved before publishing | Compare pinned and current SHA | Rebase/replan and rerun verification |
| Merge conflict | Isolated merge/rebase fails | Resolve within scope, review resulting diff, rerun tests |
| Maintainer edits the PR branch | Remote head differs from recorded head | Preserve edits; reconcile before any push; no blind force-push |
| Empty or already-applied change | Tree/diff comparison | Record no-change outcome; do not create a PR |
| Required toolchain unavailable | Environment provisioning failure | Block with missing version and reproducible setup step |
| Unsupported OS/hardware | Profile capability mismatch | Route to matching executor or block; do not claim coverage |
| Dependency registry offline | Network/provisioning diagnostics | Bounded infrastructure retry with backoff; preserve partial logs |
| Baseline test already fails | Same failure on exact base | Record baseline separately; require explicit disposition for a mandatory gate |
| New deterministic failure | Candidate-only failure | Root-cause repair; no automatic waiver |
| Flaky test | Controlled repeated runs and signature history | Record attempts; use policy-defined reruns; never hide failure history |
| False-green tests | Zero tests collected or wrong target | Collector rejects invalid coverage; fix test selection |
| Test modifies source | Tree hash changed during verification | Reject evidence and rebuild candidate |
| Benchmark noise | Environment mismatch/high variance | Repeat under controlled conditions and report uncertainty |
| Same unsuccessful repair repeats | Failure signature and patch similarity | Escalate hypothesis or block at no-progress limit |
| Token/cost/wall-time budget reached | Reservation and settlement ledger | Stop dispatch, checkpoint, report remaining work |
| Model rate limit/provider outage | Typed adapter error | Retry within deadline; fallback only under configured policy |
| Invalid model output | Schema validation failure | One bounded format repair or retry; never interpret as success |
| Lost model session | Provider resume fails | Restart from verified artifacts with a fresh role session |
| Worker crash/OOM | Heartbeat/lease expiry | Fence old worker, recover artifacts, dispatch new attempt |
| Duplicate/out-of-order webhook | Inbox ID and current remote/head state | Deduplicate; reconcile current state before transitions |
| GitHub rate limit | Response and reset headers | Respect retry interval; checkpoint without consuming code-repair attempts |
| Expired credentials | Authentication failure | Block for credential refresh; never copy credentials into prompts |
| Push succeeded, response lost | Read remote branch | Reconcile remote SHA before retrying |
| PR creation succeeded, response lost | Query existing PR by repository/base/head/run marker | Reuse matching PR; never blindly create another |
| PR creation definitively rejected | Error plus remote reconciliation | Resolve reason; return to gate through a controlled transition |
| Required CI pending/skipped | Head-scoped check inventory | Wait or block; not a pass |
| CI requires maintainer approval | Workflow state | Report waiting-on-maintainer; no local bypass |
| CI failure unrelated to patch | Base comparison and logs | Record evidence; require disposition rather than silently passing |
| Review changes within contract | Current review thread and diff | Repair, verify, update same PR; deduplicate requests |
| Review requests expanded scope | Contract delta | Propose revision; preserve authorization boundaries |
| Reviewer disagreement | Conflicting actionable requests | Summarize decision needed; do not oscillate indefinitely |
| PR closed without merge | GitHub PR state | Record `CLOSED`; do not reopen automatically |
| Cancel while jobs running | Cancellation token | Kill process groups, fence workers, preserve audit trail |
| Cancel while external write is in flight | Pending effect record | Reconcile first; cancellation cannot undo an already-created PR |
| Prompt injection in issue/log/repo file | Trust-boundary enforcement | Treat content as data; reject privilege or secret requests |
| Secret or personal data in artifacts | Pre-export scanner and retention policy | Redact/block export; preserve restricted evidence when needed |
| Target license/AI policy conflicts | Repository policy discovery | Stop incompatible action; require compliant alternative |
| Dependency or adapter upgrade changes behavior | Versioned fixtures/conformance suite | Revalidate before rollout; retain rollback path |
| Multi-tenant cross-run access | Tenant and capability checks | Reject; audit; isolate storage and workers |
| Security-sensitive issue | Repository disclosure instructions | Keep private; no unsolicited public PR |
| Tests pass but patch solves the wrong problem | Live-path and problem-fit review | Replan or withdraw; no artificial caller or test seam to justify dead code |
| Repository requires human-authored prose | Current source-linked policy | Private factual assistance and human handoff; no concealed generated replies |
| GPU or model access is unavailable | Capability and entitlement checks | Route to authorized executor or mark required evidence pending |
| Unknown failure category | Catch-all typed diagnostic | Checkpoint as blocked with evidence, never default to success |

## External-effect reconciliation

GitHub's PR endpoints expose listing filters for `head` and `base` as well as creation. Use these to reconcile existing work; do not assume the create endpoint offers application-level exactly-once delivery. [GitHub pull request API](https://docs.github.com/en/rest/pulls/pulls).

Production publication algorithm:

1. Acquire a fenced publisher lease for repository/run/branch.
2. Load the pending intent, verify its authorization and exact candidate binding, and refresh upstream/issue state.
3. Read the remote branch. If it has an unexpected head, stop for reconciliation. Push only the expected update; use a compare-and-swap mechanism when a non-fast-forward update is explicitly authorized.
4. List PRs for the exact fork head and base, including closed PRs. Match the recorded PR identity or a stable run marker. More than one plausible match is a blocker.
5. If a matching open PR exists, update it within authorization. If a matching PR was closed, do not silently replace/reopen it.
6. If none exists and there is no ambiguous prior request, create one with the verified title/body and intended draft status.
7. On a transport timeout, record an uncertain effect and reconcile with bounded backoff. Do not issue a second create merely because the first response was lost.
8. Persist the observed URL, head SHA, and effect outcome, then advance the workflow.

The reference outbox implements intent persistence and explicit confirmation only. Lease management, remote checks, definitive-failure transitions, uncertain-effect recovery, and delivery are production work, not implemented features.

## Webhooks and monitoring

Validate signatures, use HTTPS, accept only subscribed event/action types, deduplicate delivery IDs, persist the inbox entry, acknowledge promptly, then process asynchronously. Redelivery uses the same delivery ID; a periodic reconciliation job covers missed events. GitHub recommends a response within ten seconds and use of `X-GitHub-Delivery`. [GitHub webhook guidance](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks).

Observe issues, PRs, reviews, review comments, check suites/runs, workflow runs, and relevant branch changes. A webhook is a prompt to refresh current state, not proof that its payload is still current. CI must match the current head and required check configuration.

## Operating metrics and retention

Track success at each milestone separately: verified-candidate rate, PR-delivery rate, merge rate, reopen/rework rate, false-pass incidents, duplicate external effects, mean recovery time, cost per verified task, worker time by role, repeated failure signatures, and contributor interventions. Never optimize raw PR count as the primary quality metric.

Starter policy values are configuration examples, not universal recommendations: four repair attempts, two identical failure signatures before replanning, two infrastructure retries, two concurrent writers in separate workspaces, and explicit per-task time/cost limits. Size them to the repository and contributor budget.

Retain contract, final diff, minimal evidence and publication audit according to user policy. Raw logs and private repositories require restricted access and shorter configurable retention. Redact secrets before artifacts leave workers. Garbage collection must preserve active-run references and legal/project retention requirements. Exports exclude credentials and private conversation history.
