# Security model and reporting

This is an offline reference implementation, not a hardened multi-tenant service. Do not expose the event CLI or SQLite database to untrusted users or models. Event inputs are trusted attestations; the kernel checks their consistency, not their authenticity. The demo deliberately uses synthetic evidence.

A live deployment must isolate target repositories and dependency/build scripts, restrict network egress, remove host credentials from workers, authenticate event producers, verify artifact bytes/signatures, and separate publication credentials from code execution. Disable implicit credential persistence in git checkout and avoid mounting the host home, Docker socket, SSH agent or cloud metadata credentials into workers. Read-only review needs an enforced boundary, not just a prompt.

Protect against prompt injection, path/symlink traversal, environment-variable leakage, malicious package hooks, artifact tampering, stale worker responses, arbitrary webhook replay, SSRF through user-provided URLs, and cross-run or cross-tenant access. Normalize GitHub URLs and allow explicit hosts only; support enterprise hosts through separately configured trust boundaries.

Cancellation cannot undo an external request already accepted by GitHub. Reconcile uncertain effects before reporting a cancelled publication. Do not retry side effects blindly. Redact secrets from logs before export and preserve original restricted evidence only under explicit retention controls.

If this project is published, configure GitHub private vulnerability reporting and a maintainer security contact before enabling live execution. Until then, do not post secrets or exploitable details in public issues; use a private channel agreed with the repository owner. No public security contact has been invented for this local deliverable.
