# Generic repositories, Clippy, and vLLM

## One controller, composable capabilities

The workflow must be generic across repositories, not merely across GitHub organizations. Repository identity selects discovery inputs; it must not select an entirely different hard-coded workflow. Compose the effective profile from:

```text
forge adapter
+ discovered repository policy
+ language/build systems
+ task type and affected components
+ required execution capabilities
+ contributor authorization
= versioned task profile
```

Examples: Cargo does not imply a server; Python does not imply CPU-only tests; an Apache or CNCF affiliation does not establish one universal contribution policy. Monorepos can select several component profiles and an integration profile. An unknown repository starts with discovery, then emits a validated profile or a precise unsupported-capability result.

Keep execution capability and publication policy separate. A capable GPU worker does not authorize a PR. A valid publication authorization does not establish adequate GPU evidence. The kernel now supports `automation_mode: advisory` to prevent coding dispatch and candidate-bound `publication_requirements` that even preauthorized publication cannot bypass.

## Profile contract

`examples/repository-profiles.json` contains design examples, not automatically loaded integrations. A production profile includes schema version, discovered source references and commit, supported task types, language/toolchain constraints, execution requirements, check templates, evidence types, path constraints, policy decisions and publication requirements. Do not bake mutable policy text into permanent defaults.

A resolver should produce:

- `supported`: all required capabilities available and policy permits this work.
- `needs_human`: a policy or decision requires contributor/reviewer action.
- `needs_environment`: required compute, credentials or services are missing.
- `advisory_only`: private analysis is possible but coding/publication is unavailable under the applicable policy.
- `unsupported`: the system has no valid adapter or cannot interpret the policy reliably.

Save the explanation and source of each decision. Refresh policy at task start and before publication. Policy changes invalidate affected permissions and attestations; silent cached permission is unacceptable.

## Comparison

| Concern | Iggy-style service | Rust Clippy | vLLM-style inference project | Generic repository |
|---|---|---|---|---|
| Architecture discovery | Wire → SDK → dispatch → storage/consumer behavior | Compiler pass → lint → diagnostics/suggestions → live consumer | API/scheduler/model runner → backend/kernel → distributed runtime | Map actual entry points and affected dependencies |
| Toolchain | Pinned Rust plus service dependencies | Repository-pinned compiler and dev tooling | Pinned Python/native stack and selected accelerator backend | Discover build files, lockfiles and CI |
| Verification design | Compatibility and asynchronous behavior | UI/rustfix behavior, false positives/negatives, MSRV when relevant | Functional/numerical behavior and appropriate hardware/performance checks | Derive checks from task and repository |
| Meaningfulness gate | Full requested behavior exists in active server | Utility has a real use or explicitly approved API purpose | Change addresses the reported workload/backend | Verify the patch solves the actual issue |
| Resource needs | CPU/service cluster depending on task | Compatible compiler build environment | CPU, single GPU, multi-GPU or multi-node depending on task | Capability matching, not language guessing |
| Policy adaptation | Re-read actual repository rules | Applicable Rust/Clippy policy and issue constraints | Human participation and attribution requirements | Source-linked current policy |

These verification designs are proposed ContribFlow adaptations. They are not claims that every task requires every listed check.

## Clippy: lessons from your contribution

The linked chat records that PR #17519 was ultimately closed after review identified a helper with no live consumer; the clarified `NonZero::BITS` work belonged in another change. Earlier local validation had not caught that mismatch. This is historical chat evidence, not a fresh audit of the PR.

Add a **problem-fit review** before implementation and again before publication: identify the real user-visible behavior or explicitly approved internal purpose, the caller/consumer path, and how the regression demonstrates it. Do not manufacture a caller or test-only abstraction to justify a helper. Public library APIs can legitimately precede a consumer when that is the requested scope; the gate checks intent, not a universal “every function must already be called” rule.

Clippy documents UI tests against expected diagnostics and rustfix output; ContribFlow should inspect generated expectations and verify behavior, rather than automatically blessing snapshots until they pass. [Clippy testing guidance](https://doc.rust-lang.org/clippy/development/adding_lints.html).

Clippy adopts Rust's current LLM policy. That policy restricts generated comments, PR descriptions, documentation and diagnostics; generated-code submissions have conditions including disclosure and reviewer arrangements. Consequently, this profile must support private advisory work, contributor-authored public prose, and applicable human/reviewer requirements. Editing generated prose does not by itself change its origin. [Clippy policy adoption](https://doc.rust-lang.org/nightly/clippy/development/llm_usage.html), [Rust policy](https://forge.rust-lang.org/policies/llm-usage.html).

The system should present factual private notes to the contributor where public prose must be human-authored. It must not turn a request for a “human” reply into concealed machine authorship. This affects communication routing, not the architecture's ability to support the repository.

## vLLM: resource-aware task routing

The user supplied the repository's issue listing, not a selected task or award. The initial action is intake/scouting, not choosing and claiming an arbitrary issue. [vLLM issues](https://github.com/vllm-project/vllm/issues).

Current vLLM guidance uses pytest, notes limitations of CPU test coverage, and requires human involvement plus attribution/disclosure for AI-assisted work. Its profile must preserve those conditions instead of promising fully unattended submission. [vLLM contribution guide](https://docs.vllm.ai/en/latest/contributing/).

The following is ContribFlow's proposed resource design:

1. Classify the task: docs/config, CPU logic, model correctness, backend/kernel, distributed execution, or performance. Only request hardware the actual acceptance criteria need.
2. Build a capability request: operating system, architecture, backend, accelerator model/count/memory, driver/runtime versions, framework/build digest, network topology, disk/model-cache requirements and maximum cost.
3. Match an executor and reserve compute budget before provisioning. A local machine can coordinate remote workers without pretending to execute GPU tests locally.
4. Pin model and tokenizer revisions, inputs, precision, seeds, workload parameters and dependency versions. Store checksums and provenance; do not redistribute gated model weights or tokens in evidence bundles.
5. For numerical checks, define expected tolerances and acceptable nondeterminism before evaluating results. For performance, separate correctness from speed, record warmup, repetitions, hardware load and variance, and compare the same workload/environment.
6. For distributed tests, capture rank-level failures and enforce timeout/cleanup across the whole job. A surviving controller process does not mean all ranks succeeded.
7. If hardware is missing, preserve the candidate and report exactly which checks remain. A policy-approved draft can obtain remote CI evidence, but may not be marked acceptance complete beforehand.
8. Produce a final evidence pack for the contributor's required review. A preauthorized publisher still requires any candidate-bound human attestations specified by repository policy.

## CI-only evidence and draft bootstrap

Some projects run expensive checks only on an upstream PR. This requires a production extension distinct from final publication:

```text
LOCAL_CHECKS_PASSED
  → DRAFT_AUTHORIZED
  → DRAFT_OPEN_FOR_CI
  → REMOTE_VERIFYING
  → HUMAN_REVIEW_IF_REQUIRED
  → READY_FOR_REVIEW
```

The draft must clearly identify pending checks, satisfy all policy requirements that apply even to drafts, and use the same reconciliation/deduplication machinery. Required remote checks remain pending until observed for the exact head. A draft is not a workaround for missing reviewer agreement or human self-review. The current kernel intentionally has no pre-verification draft path; implement this extension with dedicated tests before using CI-dependent live profiles.

## Genericity release gates

Run fixtures across at least a documentation task, a service/API change, a compiler/linter change, a CPU numerical task and a GPU/distributed task before claiming those classes supported. Test policy denial, human handoff, missing hardware and stale profiles alongside happy paths. A standard repository may still need unsupported hardware or forbid particular automation; correct generic behavior includes explaining that limitation rather than manufacturing success.
