from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from contribflow.engine import Rejected, Store, binding, initial, reduce


def contract(mode="manual", attempts=3):
    return {"schema_version": 1, "repository": "apache/iggy", "issue": 3470,
            "base_branch": "master", "max_attempts": attempts, "publish_mode": mode,
            "required_checks": ["regression", "compatibility"],
            "acceptance": [{"id": "AC1", "description": "Timeout works", "checks": ["regression"]},
                           {"id": "AC2", "description": "Old clients work", "checks": ["compatibility"]}]}


def advance(s, event, **payload):
    payload.setdefault("binding", binding(s))
    return reduce(s, event, payload)[0]


def candidate(mode="manual", attempts=3):
    s = initial(contract(mode, attempts))
    s = advance(s, "discover", issue_open=True, eligible=True, policy_supported=True, base_sha="base-1")
    s = advance(s, "plan", contract_hash=s["contract_hash"], baseline_recorded=True)
    return advance(s, "candidate", head_sha="head-1", changed_files=2, scope_ok=True)


def evidence(s):
    return {"binding": binding(s), "checks": {c: {"status": "passed", "artifact_sha256": "hash", "runner_id": "trusted-test-runner"}
             for c in s["contract"]["required_checks"]}, "acceptance_passed": ["AC1", "AC2"]}


def ready(mode="manual"):
    s = candidate(mode)
    s = reduce(s, "verify", evidence(s))[0]
    return advance(s, "review", independent=True, blocking_findings=0, artifact_sha256="review-hash")


class ContractTests(unittest.TestCase):
    def test_valid_contract(self):
        self.assertEqual(initial(contract())["state"], "INTAKE")

    def test_unknown_acceptance_check(self):
        c = contract()
        c["acceptance"][0]["checks"] = ["imaginary"]
        with self.assertRaises(Rejected):
            initial(c)

    def test_empty_acceptance_and_bad_budget(self):
        for key, value in [("acceptance", []), ("max_attempts", 0), ("max_attempts", True), ("repository", "https://github.com/apache/iggy")]:
            c = contract()
            c[key] = value
            with self.assertRaises(Rejected):
                initial(c)


class WorkflowTests(unittest.TestCase):
    def test_unassigned_or_closed_issue_does_not_start(self):
        for field in ["issue_open", "eligible", "policy_supported"]:
            p = dict(issue_open=True, eligible=True, policy_supported=True, base_sha="base")
            p[field] = False
            with self.assertRaises(Rejected):
                reduce(initial(contract()), "discover", p)

    def test_missing_check_fails(self):
        s = candidate()
        p = evidence(s)
        del p["checks"]["compatibility"]
        with self.assertRaises(Rejected):
            reduce(s, "verify", p)

    def test_skipped_check_is_not_success(self):
        for status in ["skipped", "failed", "pending", "cancelled"]:
            s = candidate()
            p = evidence(s)
            p["checks"]["regression"]["status"] = status
            with self.assertRaises(Rejected):
                reduce(s, "verify", p)

    def test_stale_evidence_fails(self):
        s = candidate()
        for field in ["head_sha", "base_sha", "generation", "contract_hash"]:
            p = evidence(s)
            p["binding"][field] = "old"
            with self.assertRaises(Rejected):
                reduce(s, "verify", p)

    def test_incomplete_acceptance_fails(self):
        s = candidate()
        p = evidence(s)
        p["acceptance_passed"] = ["AC1"]
        with self.assertRaises(Rejected):
            reduce(s, "verify", p)

    def test_manual_publication_requires_approval(self):
        s = ready()
        with self.assertRaises(Rejected):
            advance(s, "publish", issue_eligible=True, base_current=True)
        s = advance(s, "approve", actor="owner")
        self.assertEqual(advance(s, "publish", issue_eligible=True, base_current=True)["state"], "PUBLISHING")

    def test_existing_authorization_avoids_extra_approval(self):
        s = ready("authorized")
        self.assertEqual(advance(s, "publish", issue_eligible=True, base_current=True)["state"], "PUBLISHING")

    def test_changed_base_invalidates_evidence_and_approval(self):
        s = advance(ready(), "approve", actor="owner")
        s = advance(s, "base_changed", base_sha="base-2")
        self.assertEqual(s["state"], "PLANNING")
        for key in ["evidence", "review", "approval", "head_sha"]:
            self.assertIsNone(s[key])
        with self.assertRaises(Rejected):
            advance(s, "publish", issue_eligible=True, base_current=True)

    def test_repair_has_bounded_attempts(self):
        s = candidate(attempts=1)
        s = advance(s, "repair", reason="regression failed")
        self.assertEqual(s["state"], "BLOCKED")
        self.assertEqual(s["attempt"], 1)
        s = advance(s, "discover", issue_open=True, eligible=True, policy_supported=True, base_sha="base-1")
        with self.assertRaises(Rejected):
            advance(s, "plan", contract_hash=s["contract_hash"], baseline_recorded=True)

    def test_repair_discards_evidence(self):
        s = reduce(candidate(), "verify", evidence(candidate()))[0]
        s = advance(s, "repair", reason="review found race")
        self.assertEqual(s["state"], "IMPLEMENTING")
        self.assertEqual(s["attempt"], 2)
        self.assertIsNone(s["evidence"])

    def test_no_empty_diff(self):
        s = advance(candidate(), "repair", reason="retry")
        with self.assertRaises(Rejected):
            advance(s, "candidate", head_sha="base-1", changed_files=0, scope_ok=True)

    def test_review_must_be_independent(self):
        s = reduce(candidate(), "verify", evidence(candidate()))[0]
        with self.assertRaises(Rejected):
            advance(s, "review", independent=False, blocking_findings=0, artifact_sha256="r")

    def test_pause_resume_and_cancellation(self):
        s = candidate()
        s = advance(s, "pause")
        with self.assertRaises(Rejected):
            reduce(s, "verify", evidence(s))
        s = advance(s, "resume")
        self.assertEqual(s["state"], "VERIFYING")
        s = advance(s, "cancel")
        with self.assertRaises(Rejected):
            advance(s, "resume")

    def test_publishing_cannot_pause_or_rebase(self):
        s = advance(ready("authorized"), "publish", issue_eligible=True, base_current=True)
        for event, payload in [("pause", {}), ("cancel", {}), ("base_changed", {"base_sha": "base-2"})]:
            with self.assertRaises(Rejected):
                reduce(s, event, payload)

    def test_pr_lifecycle(self):
        s = advance(ready("authorized"), "publish", issue_eligible=True, base_current=True)
        with self.assertRaises(Rejected):
            advance(s, "published", pr_url="https://github.com/attacker/other/pull/1")
        s = advance(s, "published", pr_url="https://github.com/apache/iggy/pull/123")
        s = advance(s, "ci_passed", required_checks_complete=True)
        self.assertEqual(s["state"], "AWAITING_REVIEW")
        s = advance(s, "merged", observed_merged=True)
        self.assertEqual(s["state"], "MERGED")
        with self.assertRaises(Rejected):
            advance(s, "repair", reason="late webhook")


    def test_advisory_profile_cannot_start_coding(self):
        c = contract()
        c["automation_mode"] = "advisory"
        s = initial(c)
        s = advance(s, "discover", issue_open=True, eligible=True, policy_supported=True, base_sha="base")
        with self.assertRaises(Rejected):
            advance(s, "plan", contract_hash=s["contract_hash"], baseline_recorded=True)

    def test_preauthorization_does_not_bypass_repository_requirements(self):
        s = ready("authorized")
        # Fixture-only injection; live contracts are frozen at creation.
        s["contract"]["publication_requirements"] = ["human_review"]
        with self.assertRaises(Rejected):
            advance(s, "publish", issue_eligible=True, base_current=True)
        s = advance(s, "attest", requirement="human_review", actor="contributor", artifact_sha256="review-record")
        self.assertEqual(advance(s, "publish", issue_eligible=True, base_current=True)["state"], "PUBLISHING")

    def test_base_change_invalidates_repository_attestations(self):
        s = ready("authorized")
        s["contract"]["publication_requirements"] = ["human_review"]
        s = advance(s, "attest", requirement="human_review", actor="contributor", artifact_sha256="record")
        s = advance(s, "base_changed", base_sha="new-base")
        self.assertEqual(s["attestations"], {})

    def test_stale_or_unknown_attestation_rejected(self):
        s = ready("authorized")
        s["contract"]["publication_requirements"] = ["human_review"]
        with self.assertRaises(Rejected):
            advance(s, "attest", requirement="other", actor="contributor", artifact_sha256="record")
        with self.assertRaises(Rejected):
            advance(s, "attest", requirement="human_review", actor="contributor", artifact_sha256="record", binding={})

    def test_reducer_does_not_mutate_input(self):
        s = candidate()
        before = deepcopy(s)
        reduce(s, "verify", evidence(s))
        self.assertEqual(s, before)


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "state.db"
        self.store = Store(self.path)
        self.store.create("run", contract("authorized"))

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_restarts_recover_snapshot(self):
        self.store.apply("run", "e1", 0, "pause", {})
        self.store.close()
        self.store = Store(self.path)
        self.assertEqual(self.store.get("run")[1]["state"], "PAUSED")

    def test_duplicate_delivery_is_idempotent(self):
        result = self.store.apply("run", "e1", 0, "pause", {})
        self.assertEqual(self.store.apply("run", "e1", 0, "pause", {}), result)
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM events").fetchone()[0], 1)

    def test_duplicate_id_with_different_payload_fails(self):
        self.store.apply("run", "e1", 0, "pause", {})
        with self.assertRaises(Rejected):
            self.store.apply("run", "e1", 1, "cancel", {})

    def test_concurrent_stale_version_rejected(self):
        self.store.apply("run", "e1", 0, "pause", {})
        other = Store(self.path)
        try:
            with self.assertRaises(Rejected):
                other.apply("run", "e2", 0, "resume", {})
        finally:
            other.close()
        self.assertEqual(self.store.get("run")[0], 1)

    def test_rejection_is_atomic(self):
        with self.assertRaises(Rejected):
            self.store.apply("run", "e1", 0, "publish", {})
        self.assertEqual(self.store.get("run")[0], 0)
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM events").fetchone()[0], 0)
        self.assertEqual(self.store.effects("run"), [])

    def test_publication_intent_is_durable_and_deduplicated(self):
        # Seed a trusted ready snapshot to isolate the transactional-outbox test.
        s = ready("authorized")
        self.store.db.execute("UPDATE runs SET snapshot=? WHERE id='run'", (json.dumps(s),))
        p = dict(binding=binding(s), issue_eligible=True, base_current=True)
        self.store.apply("run", "publish-1", 0, "publish", p)
        self.store.apply("run", "publish-1", 0, "publish", p)
        self.assertEqual(len(self.store.effects("run")), 1)
        self.assertEqual(self.store.effects("run")[0]["status"], "pending")
        self.store.apply("run", "confirmed", 1, "published", dict(binding=binding(s), pr_url="https://github.com/apache/iggy/pull/123"))
        self.assertEqual(self.store.effects("run")[0]["status"], "confirmed")


if __name__ == "__main__":
    unittest.main()
