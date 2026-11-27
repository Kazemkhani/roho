#!/usr/bin/env python3
"""Generate draft LaTeX evidence from immutable, independently checked archives.

No GPU, model execution or archived source execution. Tables are descriptive.
This script deliberately rejects changed archives and heterogeneous final-arm
outcomes rather than hiding differences in a compact per-pilot score.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.audit_contract_smoke import audit
from scripts.regrade_pilot import audit as regrade_archive

PINS = [
    ("Original", "roho-smoke-results.zip", None,
     "4d0eafcb592394c8e61868537de1eb7b13de0ffb311f6e2582757e9b1f81efbd", None),
    ("Contract", "roho-contract-smoke-results.zip", "contract",
     "6b5b45b09735ea57b39b5351350ff25807ba533ad6c302adb2bb73f7fa433a3b",
     "ba32136cc39d63ac98cd98d451d07324af55ee79ab0240c158c0d63244f0eae4"),
    ("Finite label", "roho-enum-smoke-results.zip", "enum",
     "e04f3f32c40784eb6e5e6b219281f9815e7a1afda78e3202d975fe15db6ffd80",
     "93a174bc377727e34c36f3a5c8527e463364bcc273ff41626121e41d977b5bb4"),
    ("Staged", "roho-staged-smoke-results.zip", "staged",
     "7180e605f1fa75101a2aa126964f90eb9e50705ea06cd164aba984c084b197ab",
     "4fa65c7194c7ef65987ea6cca87c095b3d3a351b099f5be02c71026669cd3c87"),
]


def evidence():
    rows = []
    for label, filename, profile, archive_sha, source_sha in PINS:
        path = ROOT / "results" / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != archive_sha:
            raise ValueError("Archive changed: " + filename)
        if profile:
            checked = audit(path, profile, source_sha)
        else:
            subprocess.run([sys.executable, str(ROOT / "reports/coauthor-readout/verify_evidence.py")],
                           check=True, capture_output=True, text=True)
            checked = None
        grading = regrade_archive(path)
        with zipfile.ZipFile(path) as z:
            state = json.loads(z.read("state.json"))
            outcomes = json.loads(z.read("test_outcomes.json"))
            calls = [json.loads(line) for line in z.read("model_calls.jsonl").splitlines()]
        base = outcomes["A"]
        comparison = lambda arm: sorted((r["task_id"], r["success"],
            r["input_tokens"] + r["output_tokens"]) for r in outcomes[arm])
        if any(comparison(arm) != comparison("A") for arm in outcomes):
            raise ValueError("Use a per-arm table for nonidentical outcomes: " + filename)
        if len(set(state["final_harness_hashes"].values())) != 1:
            raise ValueError("Do not collapse distinct final harnesses: " + filename)
        decisions = state["decisions"]
        rows.append({"label": label, "archive": "results/" + filename,
            "archive_sha256": archive_sha, "source_sha256": source_sha,
            "freeze_sha256": state["freeze_hash"], "arms": list(outcomes),
            "independently_regraded_episodes": grading["episodes_regraded"],
            "slots": len(decisions),
            "valid": sum("candidate_hash" in d for d in decisions),
            "directed_gate_entries": len(checked["directed_development_gate_entries"]) if checked else 0,
            "promotions": sum(state["final_harness_hashes"][arm] != state["final_harness_hashes"]["A"]
                              for arm in outcomes),
            "test_solved": sum(r["success"] for r in base), "test_n": len(base),
            "mean_task_tokens": sum(r["input_tokens"]+r["output_tokens"] for r in base)/len(base),
            "completed_calls": len(calls),
            "completed_tokens": sum(r["input_tokens"]+r["output_tokens"] for r in calls)})
    return rows


def render(rows):
    lines = [r"\begin{table*}[t]", r"\centering\small",
        r"\begin{tabular}{lrrrrrrr}", r"\toprule",
        r"Pilot & Slots & Valid & Directed gate & Promoted & Test solved & Task tokens & All tokens\\",
        r"\midrule"]
    for r in rows:
        cells = [r["label"], str(r["slots"]), str(r["valid"]), str(r["directed_gate_entries"]),
                 str(r["promotions"]), f'{r["test_solved"]}/{r["test_n"]}',
                 f'{r["mean_task_tokens"]:,.1f}', f'{r["completed_tokens"]:,}']
        lines.append(" & ".join(cells) + r"\\")
    lines.extend([r"\bottomrule", r"\end{tabular}",
        r"\caption{Completed exploratory pilots. Valid counts distinct candidates within arm/iteration;",
        r"directed gate counts slots reaching the development predicate after common eligibility.",
        r"Every final arm retained H0, allowing a shared test score within each row. Task tokens are",
        r"mean completed input-plus-output tokens per final task. All tokens include baseline, search",
        r"and final evaluation, but exclude separately recorded preflights. Different fixture seeds",
        r"and controller versions prohibit reading these scores as an improvement curve.}",
        r"\label{tab:pilots}", r"\end{table*}"])
    return "\n".join(lines) + "\n"


def main():
    rows = evidence()
    destination = ROOT / "paper/generated"
    destination.mkdir(exist_ok=True)
    (destination / "pilot_table.tex").write_text(render(rows))
    manifest = {"scope": "Descriptive completed pilots; not main-study evidence",
                "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "auditor_sha256": hashlib.sha256((ROOT / "scripts/audit_contract_smoke.py").read_bytes()).hexdigest(),
                "regrader_sha256": hashlib.sha256((ROOT / "scripts/regrade_pilot.py").read_bytes()).hexdigest(),
                "pilots": rows}
    (destination / "evidence_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"audited_pilots": len(rows), "outputs": ["pilot_table.tex", "evidence_manifest.json"]}))


if __name__ == "__main__":
    main()
