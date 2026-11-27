#!/usr/bin/env python3
"""Prospective paired, template-cluster analysis for the future main study.

Input is JSONL of frozen final-test task-attempt records, not pilot summaries.
This script does not generate data, choose a winner, pool optimizer seeds, or tune.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from roho.provenance import digest, strict_loads, verify_batch


BOOTSTRAP_SEED = 2026092201


def analysis_source_hash():
    """Bind numerical code and its provenance validator together, not just the CLI."""
    paths=("scripts/analyze_paired.py","roho/provenance.py")
    return digest({p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths})


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(rows):
    require(bool(rows), "No observations")
    indexed = defaultdict(dict)
    group_family = {}
    task_structure = {}
    for row in rows:
        for name in ("arm", "task_id", "template_group", "family"):
            require(isinstance(row.get(name), str) and bool(row[name]), "Missing string: " + name)
        for name in ("search_seed", "attempt_seed", "input_tokens", "output_tokens"):
            require(type(row.get(name)) is int and row[name] >= 0, "Invalid integer: " + name)
        require(type(row.get("success")) is bool, "Success must be boolean")
        require(row.get("split") == "test", "Only frozen final-test observations are accepted")
        group = row["template_group"]
        require(group not in group_family or group_family[group] == row["family"], "Group crosses families")
        group_family[group] = row["family"]
        structure = (row["family"], group)
        task = row["task_id"]
        require(task not in task_structure or task_structure[task] == structure, "Task changes group/family")
        task_structure[task] = structure
        unit = (task, row["attempt_seed"])
        table = indexed[(row["search_seed"], row["arm"])]
        require(unit not in table, "Duplicate task-attempt within an arm/seed")
        table[unit] = row
    seeds = sorted({key[0] for key in indexed})
    arms = sorted({key[1] for key in indexed})
    require({"A", "C", "D"} <= set(arms), "Primary contrast requires A, C and D")
    reference_counts = Counter(task for task, _ in indexed[(seeds[0], "A")])
    for seed in seeds:
        reference = set(indexed[(seed, "A")])
        require(Counter(task for task, _ in reference) == reference_counts,
                "Task/repetition coverage differs across search seeds")
        for arm in arms:
            require(set(indexed[(seed, arm)]) == reference, "Missing or mismatched paired observations")
    return indexed, seeds, arms


def contrast(base, c, d, units):
    require(bool(units), "Empty resample")
    n = len(units)
    solved = sum(base[k]["success"] for k in units)
    lost_c = sum(base[k]["success"] and not c[k]["success"] for k in units)
    lost_d = sum(base[k]["success"] and not d[k]["success"] for k in units)
    successes_c = sum(c[k]["success"] for k in units)
    successes_d = sum(d[k]["success"] for k in units)
    cost_c = sum(c[k]["input_tokens"] + c[k]["output_tokens"] for k in units)
    cost_d = sum(d[k]["input_tokens"] + d[k]["output_tokens"] for k in units)
    return {
        "n_task_attempts": n, "baseline_solved": solved, "lost_C": lost_c, "lost_D": lost_d,
        "regression_difference_D_minus_C": (lost_d - lost_c) / solved if solved else None,
        "success_difference_D_minus_C": (successes_d - successes_c) / n,
        "mean_token_ratio_D_over_C": cost_d / cost_c if cost_c else None,
    }


def quantile(values, probability):
    ordered = sorted(values)
    pos = (len(ordered) - 1) * probability
    low, high = math.floor(pos), math.ceil(pos)
    return ordered[low] + (ordered[high] - ordered[low]) * (pos - low)


def analyze(rows, replicates=10000, bootstrap_seed=BOOTSTRAP_SEED,
            success_noninferiority_margin=.05, max_token_ratio=1.10):
    require(type(replicates) is int and replicates >= 100, "At least 100 bootstrap replicates required")
    require(type(bootstrap_seed) is int and bootstrap_seed>=0,"Invalid bootstrap seed")
    require(type(success_noninferiority_margin) in (int,float) and math.isfinite(success_noninferiority_margin)
            and 0<=success_noninferiority_margin<1,"Invalid success margin")
    require(type(max_token_ratio) in (int,float) and math.isfinite(max_token_ratio)
            and max_token_ratio>0,"Invalid token-ratio margin")
    indexed, seeds, arms = validate(rows)
    metrics = ("regression_difference_D_minus_C", "success_difference_D_minus_C", "mean_token_ratio_D_over_C")
    results = {}
    for seed in seeds:
        base, c, d = (indexed[(seed, arm)] for arm in "ACD")
        units = sorted(base)
        strata = defaultdict(lambda: defaultdict(list))
        for unit in units:
            row = base[unit]
            strata[row["family"]][row["template_group"]].append(unit)
        require(all(len(groups) >= 2 for groups in strata.values()),
                "Fewer than two template groups in a family: cluster uncertainty is not estimable")
        point = contrast(base, c, d, units)
        draws = {metric: [] for metric in metrics}
        invalid = {metric: 0 for metric in metrics}
        # Reinitialize by seed identifier; order of input rows and other seeds
        # cannot alter this seed's draws. Arms share each resampled unit exactly.
        rng = random.Random(f"roho-cluster-v1:{bootstrap_seed}:{seed}")
        for _ in range(replicates):
            resample = []
            for family in sorted(strata):
                groups = strata[family]
                names = sorted(groups)
                for _ in names:
                    resample.extend(groups[rng.choice(names)])
            values = contrast(base, c, d, resample)
            for metric in metrics:
                value = values[metric]
                if value is None:
                    invalid[metric] += 1
                else:
                    draws[metric].append(value)
        intervals = {}
        for metric in metrics:
            # Never silently discard undefined draws and report a conditional CI
            # as if it covered the intended estimand.
            intervals[metric] = None if invalid[metric] else [quantile(draws[metric], .025), quantile(draws[metric], .975)]
        support = (all(intervals.values()) and
                   intervals[metrics[0]][1] < 0 and
                   intervals[metrics[1]][0] > -success_noninferiority_margin and
                   intervals[metrics[2]][1] < max_token_ratio)
        results[str(seed)] = {
            "point": point, "percentile_95_intervals": intervals,
            "undefined_draws": invalid, "groups_by_family": {f: len(g) for f, g in sorted(strata.items())},
            "joint_criteria_satisfied_conditionally": bool(support),
        }
    return {
        "analysis_version": "paired-cluster-v2", "bootstrap_seed": bootstrap_seed,
        "bootstrap_replicates": replicates, "arms": arms, "search_seeds": seeds,
        "prespecified_margins": {"success_noninferiority_margin":success_noninferiority_margin,
                                 "max_token_ratio":max_token_ratio},
        "provenance": {"status":"unbound_numerical_calculation",
                       "limit":"Direct function output is not verified research evidence; the CLI requires a frozen manifest and sealed batch."},
        "seed_specific": results,
        "interpretation": "Intervals are conditional on each selected harness and the sampled structural groups. No pooled optimizer-population claim.",
        "caveats": [
            "Requires independently reviewed structural groups; group labels alone do not establish independence.",
            "Bootstrap intervals can be unreliable with few groups; prospective precision assessment is still required.",
            "All task attempts are retained together within resampled groups; repetitions are not independent tasks.",
            "Zero denominator yields null, not zero. Any undefined draw suppresses that interval and prevents joint support.",
            "Margins must be fixed before final outcomes; passing arithmetic or provenance checks does not establish independent review or experiment authenticity.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jsonl", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--manifest",type=Path,required=True)
    parser.add_argument("--batch-seal",type=Path,required=True)
    parser.add_argument("--expected-freeze-sha",required=True,
                        help="Digest retained before opening the final test; do not derive it from an untrusted replacement manifest")
    args = parser.parse_args()
    raw = args.jsonl.read_bytes()
    rows = [strict_loads(line) for line in raw.splitlines() if line.strip()]
    manifest=strict_loads(args.manifest.read_text())
    seal=strict_loads(args.batch_seal.read_text())
    identity=verify_batch(rows,manifest,args.expected_freeze_sha,seal,analysis_source_hash())
    settings=manifest["analysis"]
    result = analyze(rows,settings["bootstrap_replicates"],settings["bootstrap_seed"],
                     settings["success_noninferiority_margin"],settings["max_token_ratio"])
    result["provenance"]=identity
    result["evidence_scope"]=("software fixture; not empirical research" if manifest["stage"]=="software_fixture"
                              else "manifest-bound final analysis; independent experimental audit still required")
    result["input_sha256"] = hashlib.sha256(raw).hexdigest()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(args.out)


if __name__ == "__main__":
    main()
