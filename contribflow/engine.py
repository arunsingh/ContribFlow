"""Trusted-controller reference kernel. No model, shell or network execution."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
from typing import Any


class Rejected(ValueError):
    """An event violates the workflow contract."""


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value: Any) -> str:
    return sha256(canonical(value).encode()).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise Rejected(message)


def validate_contract(c: dict) -> None:
    require(c.get("schema_version") == 1, "unsupported contract version")
    require(bool(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", c.get("repository", ""))), "invalid repository")
    require(type(c.get("issue")) is int and c["issue"] > 0, "issue must be positive")
    require(bool(c.get("base_branch")), "base branch required")
    require(type(c.get("max_attempts")) is int and c["max_attempts"] > 0, "positive attempt budget required")
    criteria = c.get("acceptance", [])
    require(bool(criteria), "acceptance criteria required")
    ids = [a.get("id") for a in criteria]
    require(all(isinstance(i, str) and i for i in ids) and len(ids) == len(set(ids)), "criterion IDs must be unique")
    require(all(a.get("description") and a.get("checks") for a in criteria), "each criterion needs a description and checks")
    checks = c.get("required_checks", [])
    require(bool(checks) and all(isinstance(x, str) and x for x in checks) and len(checks) == len(set(checks)), "unique required checks needed")
    require(all(set(a["checks"]) <= set(checks) for a in criteria), "criterion references unknown checks")
    require(c.get("publish_mode") in {"manual", "authorized"}, "invalid publication mode")
    require(c.get("automation_mode", "assisted") in {"assisted", "advisory"}, "invalid automation mode")
    requirements = c.get("publication_requirements", [])
    require(isinstance(requirements, list) and all(isinstance(r, str) and r for r in requirements)
            and len(requirements) == len(set(requirements)), "invalid publication requirements")


def initial(contract: dict) -> dict:
    validate_contract(contract)
    return dict(state="INTAKE", contract=deepcopy(contract), contract_hash=digest(contract),
                generation=0, attempt=0, base_sha=None, head_sha=None, evidence=None,
                review=None, approval=None, attestations={}, pr_url=None, last_failure=None)


def invalidate(s: dict) -> None:
    s.update(evidence=None, review=None, approval=None, attestations={})


def binding(s: dict) -> dict:
    return {k: s[k] for k in ("contract_hash", "generation", "base_sha", "head_sha")}


def check_binding(s: dict, payload: dict) -> None:
    require(payload.get("binding") == binding(s), "stale or mismatched evidence")


def reduce(snapshot: dict, event: str, p: dict) -> tuple[dict, dict | None]:
    """Only authenticated controller adapters may submit events in a deployment."""
    s = deepcopy(snapshot)
    state = s["state"]
    require(state not in {"MERGED", "CANCELLED", "CLOSED"}, "terminal run")
    effect = None
    if event == "cancel":
        require(state != "PUBLISHING", "reconcile publication before cancellation")
        s["state"] = "CANCELLED"
    elif event == "pause":
        require(state not in {"PAUSED", "PUBLISHING"}, "cannot pause here; reconcile external effect first")
        s.update(state="PAUSED", resume_state=state)
    elif event == "resume":
        require(state == "PAUSED", "run is not paused")
        s["state"] = s.pop("resume_state")
    elif event == "block":
        require(state != "PUBLISHING", "reconcile publication before blocking")
        require(bool(p.get("reason")), "blocker reason required")
        s.update(state="BLOCKED", last_failure=p["reason"])
        invalidate(s)
    elif event == "discover":
        require(state in {"INTAKE", "BLOCKED"}, "discovery not allowed")
        require(p.get("issue_open") is True and p.get("eligible") is True, "issue is not eligible")
        require(p.get("policy_supported") is True, "repository policy not supported")
        require(bool(p.get("base_sha")), "base SHA required")
        s.update(state="PLANNING", base_sha=p["base_sha"], head_sha=None)
        invalidate(s)
    elif event == "plan":
        require(state == "PLANNING", "planning not allowed")
        require(s["contract"].get("automation_mode", "assisted") != "advisory", "repository mode permits advisory work only")
        require(p.get("contract_hash") == s["contract_hash"], "contract changed")
        require(p.get("baseline_recorded") is True, "record baseline first")
        require(s["attempt"] < s["contract"]["max_attempts"], "attempt budget exhausted")
        s.update(state="IMPLEMENTING", attempt=s["attempt"] + 1)
    elif event == "candidate":
        require(state == "IMPLEMENTING", "candidate not allowed")
        require(bool(p.get("head_sha")) and p["head_sha"] != s["base_sha"], "empty candidate")
        require(p.get("changed_files", 0) > 0 and p.get("scope_ok") is True, "empty or out-of-scope diff")
        s.update(state="VERIFYING", head_sha=p["head_sha"], generation=s["generation"] + 1)
        invalidate(s)
    elif event == "verify":
        require(state == "VERIFYING", "verification not allowed")
        check_binding(s, p)
        results = p.get("checks", {})
        needed = s["contract"]["required_checks"]
        require(set(results) == set(needed), "missing or unexpected checks")
        require(all(r.get("status") == "passed" and r.get("artifact_sha256") and r.get("runner_id") for r in results.values()), "checks lack passing evidence")
        require(p.get("acceptance_passed") == sorted(a["id"] for a in s["contract"]["acceptance"]), "acceptance coverage incomplete")
        s.update(state="REVIEWING", evidence=deepcopy(p))
    elif event == "review":
        require(state == "REVIEWING", "review not allowed")
        check_binding(s, p)
        require(p.get("independent") is True and p.get("blocking_findings") == 0, "independent review not clear")
        require(bool(p.get("artifact_sha256")), "review artifact required")
        s.update(state="READY", review=deepcopy(p))
    elif event == "approve":
        require(state == "READY", "approval not allowed")
        check_binding(s, p)
        require(bool(p.get("actor")), "approval actor required")
        s["approval"] = deepcopy(p)
    elif event == "attest":
        require(state == "READY", "attestation not allowed")
        check_binding(s, p)
        require(bool(p.get("actor")) and bool(p.get("artifact_sha256")), "identified evidence required")
        requirement = p.get("requirement")
        require(requirement in s["contract"].get("publication_requirements", []), "unknown publication requirement")
        s["attestations"][requirement] = deepcopy(p)
    elif event == "publish":
        require(state == "READY", "publication not allowed")
        check_binding(s, p)
        require(p.get("issue_eligible") is True and p.get("base_current") is True, "refresh issue and base before publication")
        require(s["contract"]["publish_mode"] == "authorized" or s["approval"] is not None, "publication not authorized")
        require(set(s["contract"].get("publication_requirements", [])) <= set(s["attestations"]), "repository publication requirements incomplete")
        effect = {"kind": "ensure_pull_request", "repository": s["contract"]["repository"],
                  "issue": s["contract"]["issue"], "binding": binding(s)}
        s["state"] = "PUBLISHING"
    elif event == "published":
        require(state == "PUBLISHING", "publication confirmation not allowed")
        check_binding(s, p)
        pattern = r"https://github\.com/" + re.escape(s["contract"]["repository"]) + r"/pull/[1-9][0-9]*"
        require(bool(re.fullmatch(pattern, p.get("pr_url", ""))), "invalid PR URL")
        s.update(state="PR_OPEN", pr_url=p["pr_url"])
    elif event == "ci_passed":
        require(state == "PR_OPEN", "CI confirmation not allowed")
        check_binding(s, p)
        require(p.get("required_checks_complete") is True, "CI incomplete")
        s["state"] = "AWAITING_REVIEW"
    elif event == "merged":
        require(state in {"PR_OPEN", "AWAITING_REVIEW"}, "merge confirmation not allowed")
        check_binding(s, p)
        require(p.get("observed_merged") is True, "merge not observed")
        s["state"] = "MERGED"
    elif event == "closed":
        require(state in {"PR_OPEN", "AWAITING_REVIEW"}, "closure not allowed")
        require(bool(p.get("reason")), "closure reason required")
        s.update(state="CLOSED", last_failure=p["reason"])
    elif event == "repair":
        require(state in {"VERIFYING", "REVIEWING", "PR_OPEN", "AWAITING_REVIEW"}, "repair not allowed")
        require(bool(p.get("reason")), "failure reason required")
        invalidate(s)
        s["last_failure"] = p["reason"]
        if s["attempt"] >= s["contract"]["max_attempts"]:
            s["state"] = "BLOCKED"
        else:
            s.update(state="IMPLEMENTING", attempt=s["attempt"] + 1)
    elif event == "base_changed":
        require(state not in {"INTAKE", "PUBLISHING", "PAUSED"}, "base change not allowed here")
        require(bool(p.get("base_sha")) and p["base_sha"] != s["base_sha"], "new base required")
        s.update(state="PLANNING", base_sha=p["base_sha"], head_sha=None, generation=s["generation"] + 1)
        invalidate(s)
    else:
        raise Rejected(f"unknown event: {event}")
    return s, effect


class Store:
    """SQLite transactions provide local event deduplication and compare-and-swap."""
    def __init__(self, path: str | Path):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, version INTEGER NOT NULL, snapshot TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(run_id TEXT NOT NULL REFERENCES runs(id), event_id TEXT NOT NULL,
          fingerprint TEXT NOT NULL, version INTEGER NOT NULL, body TEXT NOT NULL,
          PRIMARY KEY(run_id,event_id));
        CREATE TABLE IF NOT EXISTS outbox(id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id),
          body TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending');
        """)

    def close(self):
        self.db.close()

    def create(self, run_id: str, contract: dict) -> dict:
        s = initial(contract)
        self.db.execute("INSERT INTO runs VALUES(?,0,?)", (run_id, canonical(s)))
        return s

    def get(self, run_id: str) -> tuple[int, dict]:
        row = self.db.execute("SELECT version,snapshot FROM runs WHERE id=?", (run_id,)).fetchone()
        require(row is not None, "unknown run")
        return row[0], json.loads(row[1])

    def apply(self, run_id: str, event_id: str, expected_version: int, event: str, payload: dict) -> tuple[int, dict]:
        require(bool(event_id), "event ID required")
        fingerprint = digest({"event": event, "payload": payload})
        self.db.execute("BEGIN IMMEDIATE")
        try:
            old = self.db.execute("SELECT fingerprint FROM events WHERE run_id=? AND event_id=?", (run_id, event_id)).fetchone()
            if old:
                require(old[0] == fingerprint, "event ID reused with different content")
                result = self.get(run_id)
            else:
                version, snapshot = self.get(run_id)
                require(version == expected_version, "concurrent update; reload snapshot")
                updated, effect = reduce(snapshot, event, payload)
                version += 1
                self.db.execute("UPDATE runs SET version=?,snapshot=? WHERE id=?", (version, canonical(updated), run_id))
                self.db.execute("INSERT INTO events VALUES(?,?,?,?,?)", (run_id, event_id, fingerprint, version, canonical({"event": event, "payload": payload})))
                if effect:
                    effect_id = digest({"run": run_id, "effect": effect})
                    self.db.execute("INSERT OR IGNORE INTO outbox(id,run_id,body) VALUES(?,?,?)", (effect_id, run_id, canonical(effect)))
                if event == "published":
                    self.db.execute("UPDATE outbox SET status='confirmed' WHERE run_id=? AND status='pending'", (run_id,))
                if event == "cancel":
                    self.db.execute("UPDATE outbox SET status='cancelled' WHERE run_id=? AND status='pending'", (run_id,))
                result = version, updated
            self.db.execute("COMMIT")
            return result
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def effects(self, run_id: str) -> list[dict]:
        return [dict(id=row[0], body=json.loads(row[1]), status=row[2]) for row in self.db.execute(
            "SELECT id,body,status FROM outbox WHERE run_id=? ORDER BY rowid", (run_id,))]
