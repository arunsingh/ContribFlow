"""Offline demonstrator and trusted-controller event inspection CLI."""
import argparse
import json
from pathlib import Path
from .engine import Store, binding


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="contribflow.db")
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create")
    create.add_argument("run")
    create.add_argument("contract", type=Path)
    status = commands.add_parser("status")
    status.add_argument("run")
    event = commands.add_parser("event")
    event.add_argument("run")
    event.add_argument("event_id")
    event.add_argument("expected_version", type=int)
    event.add_argument("name")
    event.add_argument("payload", type=Path)
    demo = commands.add_parser("demo")
    demo.add_argument("--run", default="demo")
    args = parser.parse_args()
    store = Store(args.db)
    try:
        if args.command == "create":
            store.create(args.run, json.loads(args.contract.read_text()))
        elif args.command == "event":
            store.apply(args.run, args.event_id, args.expected_version, args.name, json.loads(args.payload.read_text()))
        elif args.command == "demo":
            contract = {"schema_version": 1, "repository": "example/project", "issue": 1,
                        "base_branch": "main", "max_attempts": 3, "publish_mode": "authorized",
                        "required_checks": ["regression"], "acceptance": [
                            {"id": "AC1", "description": "Regression is resolved", "checks": ["regression"]}]}
            store.create(args.run, contract)
            events = [("discover", {"issue_open": True, "eligible": True, "policy_supported": True, "base_sha": "demo-base"}),
                      ("plan", {"contract_hash": store.get(args.run)[1]["contract_hash"], "baseline_recorded": True}),
                      ("candidate", {"head_sha": "demo-head", "changed_files": 1, "scope_ok": True}),
                      ("verify", {"checks": {"regression": {"status": "passed", "artifact_sha256": "synthetic-demo-evidence", "runner_id": "offline-demo"}}, "acceptance_passed": ["AC1"]}),
                      ("review", {"independent": True, "blocking_findings": 0, "artifact_sha256": "synthetic-review"}),
                      ("publish", {"issue_eligible": True, "base_current": True})]
            for name, payload in events:
                version, snapshot = store.get(args.run)
                payload["binding"] = binding(snapshot)
                store.apply(args.run, f"demo-{name}", version, name, payload)
            print("OFFLINE DEMO: synthetic evidence; no agent calls, code changes, push or PR.")
        version, snapshot = store.get(args.run)
        print(json.dumps({"version": version, "snapshot": snapshot, "outbox": store.effects(args.run)}, indent=2))
    finally:
        store.close()


if __name__ == "__main__":
    main()
