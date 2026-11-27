# Contributing

Start with an issue describing the behavior, a reproducible failure and the intended acceptance criteria. Keep changes focused. Add meaningful tests for state invariants, recovery and adapter behavior. Do not add a live service integration without documenting credential scope, failure semantics, cancellation and duplicate-effect handling.

Run from the repository root:

```bash
python -m unittest discover -s tests -v
python -m contribflow --db /tmp/contribflow-contribution-demo.db demo
```

Use a fresh demo database. Runtime code uses the Python standard library and supports Python 3.11+. Do not introduce dependencies without a clear benefit. Preserve public behavior or document migrations when changing event/contract schemas.

PR descriptions should explain the concrete behavior change and validation actually run. State any untested platform or live-service assumptions. Never include credentials, private chats, proprietary source, model output presented as human-authored, or target-repository artifacts without permission.

Contributions to this framework are under its MIT license. This does not override the license or contribution rules of repositories the framework operates on. AI assistance is permitted for this framework when disclosed and reviewed; contributors remain responsible for understanding their changes. Follow each target project's own policy for upstream work.
