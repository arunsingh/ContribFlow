# Iggy deferred polling: design lessons

Source: the user's linked Codex chat, “iggy-server-ng-Port poll wait timeout,” specifically its retained contribution handoff. The visible later turns also discussed issue scouting and changing assignment status. This case study describes that historical task context; it does not assert the issue's current state or that this project has implemented the Iggy feature.

## Historical task

The handoff concerned Apache Iggy issue #3470 and rebuilding a contribution after closed PR #3605. The old server implementation had been superseded: the active server lived at `core/server`, and the task explicitly prohibited restoring `core/server-ng` or legacy server waiters. The requested behavior crossed the binary protocol, Rust common/SDK interfaces, consumer-group routing, current server dispatch, simulator constructors, and focused integration tests.

That is a useful stress test for an agent workflow. A plausible patch in the wrong architecture could compile in isolation and still be unacceptable. A protocol field alone would not satisfy deferred polling. A large benchmark document could violate the agreed scope even if the code worked.

## Translate the handoff into enforceable requirements

| Historical requirement | ContribFlow gate |
|---|---|
| Start from current upstream, not the old PR | Base SHA pinning and architecture discovery before planning |
| Do not restore deleted server trees | Forbidden-path and architecture checks on the actual diff |
| Preserve immediate polling | Regression checks for zero timeout and existing SDK method |
| Add trailing timeout field compatibly | Wire compatibility checks for old clients and malformed partial bytes |
| Checked `Duration` conversion | Overflow and boundary tests |
| Thread timeout through consumer-group assignment | Cross-layer acceptance traceability |
| Park/retry without blocking dispatch | Concurrency/integration evidence, not only codec tests |
| Wake on readable data; timeout returns empty success | Timing-aware functional tests with bounded tolerances |
| Auto-commit only when messages are returned | Explicit negative-path test |
| HTTP remains outside first PR | Exclusion in the contract; compilation compatibility still checked |
| Update simulator constructors | Build coverage for affected consumers of the request structure |
| Benchmark CLI change only if low-risk | Optional scoped work; no automatic benchmark-script expansion |
| No long benchmark/runbook artifact | Changed-path gate and PR editorial review |
| Report only checks run | Runner-owned artifacts and evidence-derived PR body |
| DCO signoff with authorized identity | Contributor profile and publication broker, no fabricated attestation |
| No zero-change PR | Tree diff gate before publication |

## Example acceptance matrix

The example JSON groups the following historical criteria. Actual commands and package paths must be rediscovered against the current checkout before executing them.

1. Wire: old clients decode with zero wait, new clients append the timeout, partial trailing fields fail as specified.
2. SDK: existing immediate API behavior is preserved; duration-to-microseconds conversion rejects overflow; timeout reaches partition polling.
3. Server: initial poll is immediate, empty results may wait, other requests remain dispatchable, data wakes the request, expiration returns normal empty success.
4. Commit behavior: no auto-commit occurs for empty results.
5. Integration: active server paths only; simulator/HTTP request construction compiles without extending HTTP timeout behavior.
6. Scope and quality: agreed changed-file boundaries, formatting and focused tests pass; no prohibited benchmark artifact.

The historical handoff allowed an explicit `FeatureUnavailable` response as a way to expose an implementation blocker if full server support was too risky. That fallback is **not acceptance of the full deferred-polling feature**. ContribFlow must block the complete-feature contract or record a separately authorized smaller contract; it must not open a “complete” PR under the original criteria.

## What the scouting turns add

The visible scouting turns showed that issue availability can change: previously unassigned candidates may later be claimed, assigned, or already have patches. Therefore cached rankings are suggestions, not assignment authority. A repository-only workflow should record when it checked ownership and refresh before development/publication. Estimated hours are ranges with uncertainty, and CI/maintainer waiting time is tracked separately.

## Reusable lessons

Use fresh upstream evidence rather than memory. Port behavior rather than stale files. Bind every success statement to the tested tree. Treat maintainers' scope restrictions as part of the task. Keep internal artifacts out of upstream diffs unless requested. Distinguish local completion, PR delivery, and merge. Stop with a precise blocker when a required behavior remains missing.

The project does not copy the private chat transcript, commit email, or unrelated contribution history into public artifacts.
