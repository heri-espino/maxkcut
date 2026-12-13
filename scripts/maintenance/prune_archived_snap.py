#!/usr/bin/env python3
"""Retire only exact-SHA, main-reachable historical branch refs. Default read-only."""
import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / "notes/maintenance/snap-consolidation-prune.json"
REPO = "heri-espino/maxkcut"
PROTECTED = {"main", "experiment025-results", "experiment052-parallel-hyperplane-sweep",
             "experiment056-extreme-budget", "report/experiment056-current-dashboard"}
ACTIVE = ("queued", "in_progress", "waiting", "requested", "pending")

def call(*args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True, stderr=subprocess.PIPE).strip()

def api(path):
    return json.loads(call("gh", "api", "repos/" + REPO + "/" + path))

def refs():
    rows = call("gh", "api", "--paginate", "repos/" + REPO + "/branches?per_page=100",
                "--jq", '.[] | [.name,.commit.sha] | @tsv')
    return dict(line.split("\t") for line in rows.splitlines())

def open_pr_refs():
    rows = call("gh", "api", "--paginate", "repos/" + REPO + "/pulls?state=open&per_page=100",
                "--jq", '.[] | .head.ref, .base.ref')
    return set(rows.splitlines())

def active_refs():
    result = set()
    for state in ACTIVE:
        rows = call("gh", "api", "--paginate", "repos/" + REPO +
                    "/actions/runs?per_page=100&status=" + state,
                    "--jq", '.workflow_runs[].head_branch')
        result.update(rows.splitlines())
    return result

def inspect(item, current, blocked):
    name, sha = item["branch"], item["sha"]
    if name in PROTECTED or name in blocked:
        return "PROTECTED_OR_BUSY"
    if name not in current:
        return "ALREADY_ABSENT"
    if current[name] != sha:
        return "TIP_CHANGED"
    comp = api("compare/" + current["main"] + "..." + sha + "?per_page=1")
    if comp["ahead_by"] != 0 or comp["status"] not in ("behind", "identical"):
        return "UNMERGED_KEEP"
    return "SAFE_TO_DELETE"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--output", default="branch-prune-receipt.json")
    args = parser.parse_args()
    inv = json.loads(INVENTORY.read_text())
    assert inv["repository"] == REPO and set(inv["protected"]) == PROTECTED
    candidates = inv["candidates"]
    assert len({x["branch"] for x in candidates}) == len(candidates)
    assert not PROTECTED.intersection(x["branch"] for x in candidates)
    assert all(len(x["sha"]) == 40 and all(c in "0123456789abcdef" for c in x["sha"]) for x in candidates)
    initial = refs()
    if "main" not in initial:
        raise RuntimeError("main not found")
    blocked = open_pr_refs() | active_refs()
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        call("git", "init", "--bare", tmp)
        call("git", "remote", "add", "origin", "https://github.com/" + REPO + ".git", cwd=tmp)
        for item in candidates:
            row = dict(item)
            try:
                status = inspect(item, initial, blocked)
                if status == "SAFE_TO_DELETE" and args.execute:
                    # Recheck current refs and every nonterminal state immediately before mutation.
                    status = inspect(item, refs(), open_pr_refs() | active_refs())
                    if status == "SAFE_TO_DELETE":
                        name, sha = item["branch"], item["sha"]
                        ref = "refs/heads/" + name
                        # Explicit deletion lease: no rewriting a branch; reject concurrent tip movement.
                        call("git", "push", "--force-with-lease=" + ref + ":" + sha,
                             "origin", ":" + ref, cwd=tmp)
                        status = "DELETED" if name not in refs() else "DELETE_NOT_CONFIRMED"
                row["status"] = status
            except (subprocess.CalledProcessError, KeyError, ValueError) as exc:
                row["status"] = "ERROR_KEEP"
                row["error_type"] = type(exc).__name__
            rows.append(row)
            print(row["branch"], row["status"], flush=True)
    final = refs()
    receipt = {"mode": "execute" if args.execute else "audit", "initial_count": len(initial),
               "final_count": len(final), "deleted": sum(x["status"] == "DELETED" for x in rows),
               "remaining": final, "details": rows}
    Path(args.output).write_text(json.dumps(receipt, indent=2) + "\n")
    if any(x["status"] in ("ERROR_KEEP", "DELETE_NOT_CONFIRMED") for x in rows):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
