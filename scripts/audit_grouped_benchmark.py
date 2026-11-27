#!/usr/bin/env python3
"""Build a local review packet, not a main-study dataset or model result."""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from benchmark.catalog import GROUPS, split_plan
from benchmark.contracts import canonical, digest, grade
from benchmark.generate import instantiate
from benchmark.reference import solve

REVIEW_SEED = 2026092202
SOURCE_FILES = ["benchmark/__init__.py","benchmark/catalog.py","benchmark/contracts.py",
                "benchmark/generate.py","benchmark/reference.py","benchmark/adapter.py",
                "roho/agent.py","tests/test_grouped_benchmark.py","scripts/audit_grouped_benchmark.py"]


def build_review(output_dir):
    checked = subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-q"],
                             cwd=ROOT,text=True,capture_output=True,check=True)
    count = re.search(r"Ran (\d+) tests",checked.stderr)
    if not count:
        raise ValueError("Could not identify test-suite count")
    rows,group_rows = [],[]
    negative_checks=0
    for group in GROUPS:
        public_hashes,solution_hashes = set(),set()
        for variant in range(6):
            task=instantiate(group.group_id,REVIEW_SEED,variant)
            solution=solve(task)
            files={**task.files,**dict(solution.artifacts)}
            answer=solution.answer or "acknowledged"
            if not grade(task,solution,answer,files,True).success:
                raise ValueError("Reference rejected: "+task.task_id)
            if grade(task,solution,answer,files,False).success:
                raise ValueError("Unfinished reference accepted")
            if grade(task,solution,answer,{**files,"unrelated.json":"null"},True).success:
                raise ValueError("Extra output accepted")
            invalid=dict(files)
            wrong='{"wrong_contract":true}'
            if task.outputs:
                invalid[task.outputs[0]]=wrong
            if grade(task,solution,wrong,invalid,True).success:
                raise ValueError("Wrong output accepted")
            negative_checks+=3
            public_hashes.add(digest([task.prompt,task.files,task.outputs]))
            solution_hashes.add(digest(asdict(solution)))
            rows.append({"scope":"PUBLIC REVIEW EXAMPLE; NEVER MAIN FINAL TEST",
                         "variant":variant,"task":task.public(),"reference":asdict(solution)})
        if len(public_hashes)!=6 or len(solution_hashes)<2:
            raise ValueError("Fixture variation failed: "+group.group_id)
        group_rows.append({"group_id":group.group_id,"family":group.family,"mechanism":group.mechanism,
                           "review_instances":6,"distinct_public_fixtures":len(public_hashes),
                           "distinct_reference_outputs":len(solution_hashes),"independent_review":"pending"})
    plan=split_plan(REVIEW_SEED)
    manifest={"status":"candidate benchmark; not independently reviewed or frozen",
              "created_at":datetime.now(timezone.utc).isoformat(),"review_seed":REVIEW_SEED,
              "source_sha256":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCE_FILES},
              "software_tests_passed":int(count[1]),"candidate_groups":len(GROUPS),
              "groups_by_family":dict(Counter(g.family for g in GROUPS)),
              "review_reference_cases":len(rows),"review_negative_checks":negative_checks,
              "review_data_sha256":digest(rows),"model_episodes":0,"main_test_instances_materialized":0,
              "illustrative_group_allocation":{split:len(groups) for split,groups in plan.items()},
              "group_allocation_note":"Only counts; main group assignment, sampling seeds and custody are not frozen.",
              "groups":group_rows,
              "limits":["Separate solver code is not independent authorship or human review.",
                        "Sixty mechanism labels do not prove sixty independent solution structures.",
                        "Reference-interface traces use a scripted test double, never an LLM or optimizer.",
                        "The adapter is an object boundary, not evaluator-owned process isolation.",
                        "No model difficulty, stability, timing, efficacy or statistical power is established.",
                        "No protected final test has been generated, evaluated or opened."]}
    output_dir.mkdir(parents=True,exist_ok=True)
    (output_dir/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    (output_dir/"review_tasks.jsonl").write_text("\n".join(canonical(row) for row in rows)+"\n")
    lines=["# Candidate benchmark catalogue — independent review requested","",
           "These are public review examples, not main-test data or model results.","",
           "## Review decisions","",
           "Check each task's instruction, inputs and expected outcome in review_tasks.jsonl.",
           "For each proposed group, approve, amend or merge its solution structure; note",
           "ambiguous contracts, answer shortcuts, unrealistic tool requirements and business",
           "relevance. Inspect the manually calculated checks in tests/test_grouped_benchmark.py.",
           "Approval requires a named reviewer, rationale and frozen file hashes; it is not",
           "inferred from automated tests. Use benchmark/REVIEW.md for the overlap checklist.","",
           "## Candidate mechanisms","",
           "| Group | Proposed mechanism | Distinct answers / six review variants | Review |",
           "|---|---|---:|---|"]
    for row in group_rows:
        lines.append(f'| {row["group_id"]} | {row["mechanism"]} | {row["distinct_reference_outputs"]} | Pending |')
    lines += ["","## Verification scope","",f'{len(rows)} reference cases and {negative_checks} negative-output checks passed.',
              f'{count[1]} local software tests passed. No model evaluation occurred.',
              "Distinct output counts detect one narrow shortcut; they do not measure task difficulty,",
              "semantic diversity, independence or generalization. The draft final-test generation",
              "path is deliberately unavailable pending reviewed group definitions and a freeze."]
    (output_dir/"CATALOGUE.md").write_text("\n".join(lines)+"\n")
    return {key:manifest[key] for key in ("status","candidate_groups","review_reference_cases",
            "review_negative_checks","software_tests_passed","model_episodes","main_test_instances_materialized")}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=ROOT/"output/benchmark-review")
    args=parser.parse_args()
    print(json.dumps(build_review(args.out_dir),indent=2))


if __name__=="__main__":
    main()
