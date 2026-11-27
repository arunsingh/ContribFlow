# ContribFlow

**An evidence-gated agent architecture for taking an authorized open-source issue from intake to a reviewable pull request.**

ContribFlow is designed for a contributor who supplies a GitHub issue or repository, authorizes a scope of work, and lets specialized agents investigate, implement, test, debug, refine, and prepare a PR. It incorporates lessons from Apache Iggy and rust-clippy contributions, with a resource-aware vLLM profile: upstream architecture changes, obsolete patches, compatibility constraints, scope discipline, and truthful verification.

This repository contains the architecture and a working **offline workflow reference kernel**. It is not yet an autonomous coding service. The kernel does not call models, clone repositories, execute tests in a target repository, push code, or create real PRs. Live integrations and their release gates are specified in [the implementation roadmap](docs/ROADMAP.md).

## Start here

- [System architecture and agent responsibilities](docs/ARCHITECTURE.md)
- [States, recovery, and future scenarios](docs/OPERATIONS.md)
- [Acceptance, evidence, and adapter contracts](docs/CONTRACTS.md)
- [Generic profiles: Iggy, rust-clippy, vLLM](docs/REPOSITORY_PROFILES.md)
- [Iggy contribution case study](docs/IGGY_CASE_STUDY.md)
- [Worker instructions](agents/ROLES.md)
- [Implementation roadmap and release gates](docs/ROADMAP.md)
- [Security and trust boundaries](SECURITY.md)

## Run the reference kernel

Requires Python 3.11+; the runtime uses only the standard library.

```bash
python -m unittest discover -s tests -v
python -m contribflow --db /tmp/contribflow-demo.db demo
python -m contribflow --db /tmp/contribflow-demo.db status demo
```

Use a fresh database or a distinct `demo --run` name for another run. The demo uses synthetic evidence and stops at `PUBLISHING` with a durable PR intent in its outbox. It performs **no external actions**.

To create a historical Iggy example run:

```bash
python -m contribflow --db /tmp/iggy-example.db create iggy-3470 examples/iggy-3470.json
python -m contribflow --db /tmp/iggy-example.db status iggy-3470
```

The `event RUN EVENT_ID EXPECTED_VERSION NAME PAYLOAD_FILE` command accepts trusted-controller events for experimentation. It is not a secure public API and must not be exposed to a model or untrusted caller. See the authentication and evidence requirements in the architecture.

## Intended end-user experience

The following interface is the **target product contract, not an implemented command**:

```text
contribflow solve https://github.com/OWNER/REPO/issues/NUMBER \
  --profile my-contributor-profile --publish when-verified
```

Once configured, the system retrieves repository rules and the issue, confirms eligibility, generates acceptance criteria, prepares an isolated environment, performs bounded development/debugging cycles, verifies the exact candidate, and opens one PR when the publication authorization and evidence permit it. CI and maintainer revision cycles continue on that PR within the same authorized scope.

A repository-only input enters discovery. It can rank eligible issues, but must not silently claim issues or treat an unassigned issue as awarded. A concrete issue or explicit selection policy is needed before development starts.

## What works today

| Capability | Status |
|---|---|
| Durable SQLite state and event journal | Implemented |
| Event deduplication and optimistic concurrency | Implemented |
| Acceptance/check coverage gates | Implemented for trusted input events |
| Evidence binding to contract, generation, base, and head | Implemented |
| Retry limits, pause/resume, blockers, stale-base invalidation | Implemented |
| Manual or preauthorized publication gate | Implemented |
| Advisory mode and candidate-bound repository attestations | Implemented for trusted events |
| Atomic PR-intent outbox and confirmation | Implemented; no delivery worker |
| Offline demo and workflow tests | Implemented |
| Live GitHub intake, assignment and policy detection | Specified |
| Coding agents and isolated execution | Specified |
| Verified artifact storage, model budgets and worker leases | Specified |
| Real push, PR reconciliation, webhooks and CI monitoring | Specified |

Passing this kernel's tests does not establish the correctness of an upstream contribution. A live deployment must obtain evidence from independent execution services, rather than trusting agent-written JSON.

## License and project status

MIT licensed; see [LICENSE](LICENSE). ContribFlow's license covers this repository's original implementation and documentation. Upstream patches must follow their target repository's licensing and contribution requirements. ContribFlow is independent of Apache, CNCF, GitHub, and OpenAI; organization names describe intended integrations and examples.

Source repository: [arunsingh/ContribFlow](https://github.com/arunsingh/ContribFlow). Package-name and trademark availability have not been checked. See [CONTRIBUTING.md](CONTRIBUTING.md) for development and [GOVERNANCE.md](GOVERNANCE.md) for project decisions.
