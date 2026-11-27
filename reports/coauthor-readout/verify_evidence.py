"""Independently reconcile the co-author snapshot against the preserved GPU ZIP.

Run from any directory: python3 reports/coauthor-readout/verify_evidence.py
No model, network, extraction, or modification of the experiment is required.
"""
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
archive = ROOT / "results/roho-smoke-results.zip"
snapshot = json.loads((ROOT / "reports/coauthor-readout/artifact.json").read_text())["snapshot"]["datasets"]
assert hashlib.sha256(archive.read_bytes()).hexdigest() == "4d0eafcb592394c8e61868537de1eb7b13de0ffb311f6e2582757e9b1f81efbd"
with ZipFile(archive) as z:
    assert z.testzip() is None
    state = json.loads(z.read("state.json"))
    summary = json.loads(z.read("test_summary.json"))
    outcomes = json.loads(z.read("test_outcomes.json"))
    calls = [json.loads(x) for x in z.read("model_calls.jsonl").splitlines()]
    episodes = [json.loads(z.read(p)) for p in z.namelist() if p.startswith("episodes/") and p.endswith(".json")]

assert len(episodes) == 30 and len(calls) == 84
assert len(set(state["final_harness_hashes"].values())) == 1
assert len(state["decisions"]) == 3 and not any(x["eligible"] for x in state["decisions"])
ledger = defaultdict(lambda: {"calls": 0, "input_tokens": 0, "output_tokens": 0, "total_tokens": 0, "model_call_seconds": 0.0})
for c in calls:
    row = ledger[c["scope"]]
    row["calls"] += 1
    for field in ("input_tokens", "output_tokens"):
        row[field] += c[field]
        row["total_tokens"] += c[field]
    row["model_call_seconds"] += c["seconds"]
assert sum(c["total_tokens"] for c in ledger.values()) == 20830
for row in snapshot["runtime_ledger"]:
    for field, value in ledger[row["scope"]].items():
        assert abs(value - row[field]) < 0.0001, (row["scope"], field)

baseline = {t["task_id"]: t for t in outcomes["A"]}
for row in snapshot["arm_results"]:
    arm = row["arm_code"]
    tasks = outcomes[arm]
    assert len(tasks) == len({t["task_id"] for t in tasks}) == row["test_count"] == 5
    solved = sum(t["success"] for t in tasks)
    tokens = sum(t["input_tokens"] + t["output_tokens"] for t in tasks)
    lost = sum(baseline[t["task_id"]]["success"] and not t["success"] for t in tasks)
    assert solved == row["solved_count"] == 3
    assert solved / len(tasks) == row["test_success_rate"] == summary["arms"][arm]["success"]
    assert tokens / len(tasks) == row["mean_task_tokens"] == 602.6
    assert lost == row["lost_successes"] == 0
    assert sum(t["success"] for t in baseline.values()) == row["previously_solved"] == 3
    assert row["search_tokens"] == (ledger[arm]["total_tokens"] if arm != "A" else 0)
    assert row["final_harness_hash"] == state["final_harness_hashes"][arm]
for row in snapshot["task_results"]:
    task = baseline[row["task_id"]]
    for field in ("success", "termination_reason", "steps", "input_tokens", "output_tokens", "tool_errors"):
        assert row[field] == task[field], field
    assert row["total_tokens"] == task["input_tokens"] + task["output_tokens"]
for row in snapshot["proposal_results"]:
    proposal = state["proposals"][f'{row["arm_code"]}:0:0']
    assert row["proposed_change"] == proposal["text"]
    assert row["diagnosis"] == proposal["diagnosis"]

print(json.dumps({
    "status": "PASS", "artifact": "results/roho-smoke-results.zip",
    "archive_bytes": archive.stat().st_size, "episodes": len(episodes),
    "completed_calls": len(calls), "completed_tokens": 20830,
    "model_call_seconds": sum(c["seconds"] for c in calls),
    "arms": list(outcomes), "test_tasks_per_arm": 5, "test_successes_per_arm": 3,
    "accepted_mutations": 0, "distinct_final_harnesses": 1,
    "note": "Descriptive feasibility evidence; no inferential or safety claim."
}, indent=2))
