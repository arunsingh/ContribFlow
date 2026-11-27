# Validation record

Date: 27 November 2026. Local interpreter: Python 3.14.7.

## Executed

- `python3 -m unittest discover -s tests -v`: **29 tests passed**.
- `python3 -m contribflow --db <fresh-local-database> demo`: completed the offline lifecycle through `PUBLISHING` with one pending outbox intent.
- Parsed both JSON example files successfully.
- Checked relative Markdown file links for existing targets.

The suite exercises invalid contracts, eligibility denial, advisory-only dispatch prevention, missing/skipped checks, incomplete acceptance, stale candidate bindings, independent review, publication authorization, repository-specific attestations, evidence invalidation, bounded repairs, pause/resume, publication cancellation restrictions, PR lifecycle, restart persistence, duplicate delivery, changed-content event-ID reuse, concurrent update rejection, transaction rollback and publication-intent deduplication.

The demo is explicitly synthetic. Its artifact identifiers and commit names are placeholders. No real coding agent, target-repository test, GitHub push, PR creation, CI run, GPU workload or distributed test was performed. No model or cloud-compute charges were incurred by running the reference kernel.

## Not yet validated

Python 3.11–3.13 and the prepared remote CI workflow; package publishing/name availability; live provider/forge adapters; artifact authentication; sandbox security; resource budgets; publication delivery/reconciliation; production database migrations; GPU/distributed execution; and any claim of autonomous upstream issue resolution. These have explicit implementation and release gates in ROADMAP.md.
