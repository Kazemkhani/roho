#!/usr/bin/env python3
"""Read-only, stdlib audit of the frozen contract-v2 pilot result ZIP.

Does not execute archived code, extract files, load model weights, repair proposals,
or modify experimental evidence. Its JSON is descriptive, not a significance test.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import zipfile
from itertools import combinations, product


FROZEN_SOURCE_SHA256 = "ba32136cc39d63ac98cd98d451d07324af55ee79ab0240c158c0d63244f0eae4"
EXPECTED_KEYS = {f"{arm}:0:{slot}" for arm in "BCDE" for slot in range(3)}
H0 = {
    "system_prompt": "Complete the user's task using available tools. Be concise.",
    "tool_policy": "standard", "context_policy": "recent",
    "verification_policy": "none", "recovery_policy": 0, "memory_policy": "none",
}
STAGED_OPTIONS = {"tool_policy": ["standard", "calculate_first"],
                  "context_policy": ["recent", "preserve_first"],
                  "verification_policy": ["none", "artifact_exists"],
                  "recovery_policy": [0, 1, 2], "memory_policy": ["none", "last_results"]}
STAGED_MASKS = {"tool_selection": ["tool_policy", "system_prompt"],
               "tool_argument": ["system_prompt", "recovery_policy"],
               "context": ["context_policy", "memory_policy"],
               "planning": ["system_prompt", "memory_policy", "tool_policy"],
               "verification": ["verification_policy", "system_prompt", "recovery_policy"],
               "recovery": ["recovery_policy", "context_policy", "system_prompt"], "unknown": []}


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"))


def staged_language(parent, allowed, budget):
    """Independent finite-plan construction; never import/execute archived runtime."""
    language = {canonical({"abstain": True})}
    for size in range(1, min(budget, len(allowed)) + 1):
        for selected in combinations(sorted(allowed), size):
            domains = [[None] if component == "system_prompt" else
                       [v for v in STAGED_OPTIONS[component] if v != parent[component]]
                       for component in selected]
            language.update(canonical({"changes": dict(zip(selected, values))})
                            for values in product(*domains))
    return sorted(language)


def audit_stages(state, training_rows):
    evidence = []
    for row in sorted(training_rows, key=lambda r: r["task_id"]):
        if row["success"] or len(evidence) == 3:
            continue
        first = row["model_events"][0]["messages"][1]["content"]
        require("\nAvailable virtual files: " in first, "Cannot reconstruct training prompt")
        evidence.append({"task_id": row["task_id"], "prompt": first.rsplit("\nAvailable virtual files: ", 1)[0],
                         "termination_reason": row["termination_reason"],
                         "events": canonical(row["events"][-4:])[:1800]})
    attributed, stage_counts = [], Counter()
    for key, cache in state["proposal_stages"].items():
        require(key in EXPECTED_KEYS and cache["version"] == "staged-plan-v1", "Unknown staged slot")
        arm, iteration, slot = key.split(":")
        diagnosis = state["diagnoses"][key]["failure_class"] if arm in "CDE" else "unknown"
        allowed = STAGED_MASKS[diagnosis] if arm in "CDE" else list(H0)
        budget = 1 if arm == "E" else 3
        seed = state["config"]["seed"] + 1000 * int(iteration) + int(slot)
        choices = staged_language(H0, allowed, budget)
        expected_context = digest({"parent": H0, "evidence": evidence, "allowed": allowed,
            "budget": budget, "slot": int(slot), "diagnosis": diagnosis,
            "version": "staged-plan-v1", "operators": "effective-v2", "seed": seed, "choices": choices})
        require(cache["context_hash"] == expected_context, key + " context hash mismatch")
        phases = cache["calls"]
        require(set(phases) <= {"plan", "prompt", "hypothesis"}, "Unknown proposal phase")
        if not phases:
            require(key not in state["proposals"], "Proposal exists without completed plan")
            continue
        require("plan" in phases and phases["plan"]["text"] in choices, key + " invalid finite plan")
        plan = json.loads(phases["plan"]["text"])
        abstained = plan == {"abstain": True}
        changes = plan.get("changes", {})
        drafts_prompt = "system_prompt" in changes
        expected_bodies = {"plan": {"parent": H0, "training_failures": evidence,
            "allowed_components": allowed, "component_budget": budget, "proposal_slot": int(slot)}}
        if drafts_prompt:
            expected_bodies["prompt"] = {"parent": H0, "training_failures": evidence,
                "selected_changes": copy_json(changes), "proposal_slot": int(slot)}
            if "prompt" in phases:
                changes["system_prompt"] = phases["prompt"]["text"]
        if not abstained:
            expected_bodies["hypothesis"] = {"parent": H0, "training_failures": evidence, "changes": changes}
        for name, row in phases.items():
            require(name in expected_bodies, key + " unexpected draft after abstention/enum-only plan")
            messages = row["messages"]
            require(len(messages) == 2 and messages[0]["role"] == "system" and messages[1]["role"] == "user",
                    key + " incorrect stage roles")
            require(json.loads(messages[1]["content"]) == expected_bodies[name], key + " stage evidence mismatch")
            allowance, offset = {"plan": (384, 0), "prompt": (192, 1), "hypothesis": (192, 2)}[name]
            finite = choices if name == "plan" else None
            require(row["max_new_tokens"] == allowance and row["seed"] == seed + offset
                    and row["temperature"] == .7, key + " phase parameters changed")
            require(row["request_hash"] == digest({"messages": messages, "allowance": allowance,
                    "seed": seed + offset, "temperature": .7, "choices": finite}), key + " request hash mismatch")
            usage = row["usage"]
            require(usage["scope"] == arm and usage["seed"] == seed + offset and usage["temperature"] == .7,
                    key + " phase metering metadata mismatch")
            require(usage["decoder"] == ("finite-json-enum-v1" if finite else "unconstrained"),
                    key + " phase decoder mismatch")
            attributed.append(usage)
            stage_counts[name] += 1
        if key in state["proposals"]:
            saved = state["proposals"][key]
            expected_names = {"plan"} if abstained else ({"plan", "hypothesis", "prompt"}
                                                         if drafts_prompt else {"plan", "hypothesis"})
            require(set(phases) == set(saved["stage_names"]) == expected_names, key + " incomplete assembled proposal")
            hypothesis = "Controller: model selected abstain." if abstained else phases["hypothesis"]["text"]
            require(saved["text"] == canonical({"changes": changes, "hypothesis": hypothesis}),
                    key + " model proposal was altered")
            require(saved["status"] == ("abstained" if abstained else "generated"), key + " incorrect proposal status")
            require(saved["context_hash"] == expected_context, key + " saved proposal context mismatch")
            expected_usage = {f: sum(c["usage"][f] for c in phases.values())
                              for f in ("input_tokens", "output_tokens", "seconds")}
            equal_summary(expected_usage, saved["usage"], key + " assembled proposal costs")
    return attributed, dict(stage_counts)


def copy_json(value):
    return json.loads(canonical(value))


def digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def parse_object(text):
    text = text.strip()
    if text.startswith("```json\n") and text.endswith("```"):
        text = text[8:-3].strip()
    elif text.startswith("```\n") and text.endswith("```"):
        text = text[4:-3].strip()
    value = json.loads(text)
    require(isinstance(value, dict), "Not a JSON object")
    return value


def diagnosis_from_raw(text):
    try:
        value = parse_object(text)
    except (ValueError, TypeError):
        return "unknown", "invalid_json"
    if set(value) != {"failure_class"}:
        return "unknown", "invalid_keys"
    label = value["failure_class"]
    if not isinstance(label, str) or label not in {
        "tool_selection", "tool_argument", "context", "planning", "verification", "recovery", "unknown"
    }:
        return "unknown", "invalid_label"
    return label, "abstained" if label == "unknown" else "valid"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_members(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        entries = archive.infolist()
        names = [p.filename for p in entries]
        require(len(names) == len(set(names)), "Duplicate ZIP member")
        require(sum(p.file_size for p in entries) < 100_000_000, "Oversized ZIP")
        require(archive.testzip() is None, "ZIP CRC failure")
        for name in names:
            path = PurePosixPath(name)
            require(not path.is_absolute() and ".." not in path.parts, "Unsafe ZIP path")
        return {p.filename: archive.read(p) for p in entries if not p.is_dir()}


def summary(rows):
    require(bool(rows), "Empty evaluation")
    require(len({r["task_id"] for r in rows}) == len(rows), "Duplicate task IDs")
    require(all(type(r["success"]) is bool for r in rows), "Non-boolean success")
    return {"n": len(rows), "success": sum(r["success"] for r in rows) / len(rows),
            "mean_tokens": sum(r["input_tokens"] + r["output_tokens"] for r in rows) / len(rows)}


def equal_summary(actual, expected, label):
    for key, value in actual.items():
        require(key in expected and math.isclose(value, expected[key], rel_tol=1e-10, abs_tol=1e-10),
                f"{label}: {key} mismatch")


def retention(parent, child):
    p = {r["task_id"]: r["success"] for r in parent}
    c = {r["task_id"]: r["success"] for r in child}
    require(len(p) == len(parent) and len(c) == len(child) and p.keys() == c.keys(),
            "Retention pairing mismatch")
    solved = sum(p.values())
    lost = sum(p[k] and not c[k] for k in p)
    return {"lost": lost, "previously_solved": solved, "rate": lost / solved if solved else None}


def audit(path, profile="contract", expected_source_sha=None):
    blob = Path(path).read_bytes()
    members = load_members(blob)
    read = lambda name: json.loads(members[name])
    source_blob = members["source.zip"]
    source_sha = hashlib.sha256(source_blob).hexdigest()
    expected = expected_source_sha or (FROZEN_SOURCE_SHA256 if profile == "contract" else None)
    require(expected is not None, "Enum audit requires the independently recorded source SHA")
    require(source_sha == expected, "Source ZIP differs from prospective freeze")
    provenance = read("notebook_provenance.json")
    require(provenance["source_zip_sha256"] == source_sha, "Provenance SHA mismatch")
    require(provenance["optimization_error"] is None and provenance["evaluation_error"] is None,
            "Partial/error run: not eligible for completed-run audit")
    source = load_members(source_blob)
    source_code = {PurePosixPath(k).name: v.decode() for k, v in source.items()
                   if PurePosixPath(k).parent == PurePosixPath("roho/roho") and k.endswith(".py")}
    require(bool(source_code), "No runtime source in archive")
    state = read("state.json")
    config = state["config"]
    require(profile in {"contract", "enum", "staged"}, "Unknown audit profile")
    config_name = "kaggle-" + profile + "-smoke.json"
    require(config == json.loads(source["roho/configs/" + config_name]),
            "Config differs from prospective freeze")
    require(state["source_hash"] == digest(source_code), "Runtime source hash mismatch")
    require(state["backend"] == "hf" and state["frozen"] is True, "Not a frozen real-model run")
    require(state["signature"] == digest({"config": config, "source": state["source_hash"], "backend": "hf"}),
            "Run signature mismatch")
    hashes = {arm: digest(row["harness"]) for arm, row in state["arms"].items()}
    require(set(hashes) == set("ABCDE"), "Unexpected arms")
    require(all(row["complete"] for row in state["arms"].values()), "Incomplete arm")
    require(hashes == state["final_harness_hashes"], "Final harness hash mismatch")
    require(state["freeze_hash"] == digest({"signature": state["signature"], "harnesses": hashes}),
            "Freeze hash mismatch")
    require(hashes["A"] == digest(H0), "Fixed harness changed")
    model = read("model.json")
    require(model["revision"] == config["revision"] and model["model_id"] == config["model_id"]
            and model["dtype"] == "float32", "Model mismatch")

    episodes = [json.loads(value) for name, value in members.items()
                if name.startswith("episodes/") and name.endswith(".json")]
    indexed = defaultdict(list)
    for row in episodes:
        require(row["backend"] == "huggingface-local", "Non-HF episode")
        split = row["task_id"].split("-", 1)[0]
        require(split in {"train", "dev", "test"}, "Unknown task split")
        indexed[(row["namespace"], row["harness_sha256"], split)].append(row)
    baseline_train = indexed[("shared-baseline", digest(H0), "train")]
    baseline_dev = indexed[("shared-baseline", digest(H0), "dev")]
    require(len(baseline_train) == len(baseline_dev) == 5, "Baseline count mismatch")
    equal_summary(summary(baseline_train), state["baseline"]["train"], "Baseline train")
    equal_summary(summary(baseline_dev), state["baseline"]["dev"], "Baseline dev")
    ptrain, pdev = summary(baseline_train), summary(baseline_dev)
    baseline_cost = summary(baseline_train + baseline_dev)["mean_tokens"]

    decisions = {f"{d['arm']}:{d['iteration']}:{d['slot']}": d for d in state["decisions"]}
    require(len(decisions) == len(state["decisions"]), "Duplicate decision slot")
    require(set(decisions) <= EXPECTED_KEYS, "Unexpected candidate slot")
    candidates, gate_entries, qualified = set(), [], defaultdict(list)
    for key, decision in sorted(decisions.items()):
        if "candidate_hash" not in decision:
            require(decision["eligible"] is False, "Invalid candidate marked eligible")
            continue
        arm = decision["arm"]
        candidate_hash = decision["candidate_hash"]
        proposal = parse_object(state["proposals"][key]["text"])
        require(set(proposal) == {"changes", "hypothesis"} and isinstance(proposal["changes"], dict),
                key + " accepted proposal schema mismatch")
        child = {**H0, **proposal["changes"]}
        if profile == "staged":
            require(set(proposal["changes"]) <= set(H0), key + " forbidden component")
            require(all(type(child[k]) is type(v[0]) and child[k] in v for k, v in STAGED_OPTIONS.items()),
                    key + " invalid effective operator value")
            require(isinstance(child["system_prompt"], str) and child["system_prompt"].strip(),
                    key + " empty generated prompt")
            if arm in "CDE":
                require(set(proposal["changes"]) <= set(STAGED_MASKS[state["diagnoses"][key]["failure_class"]]),
                        key + " effective mask violated")
        require(digest(child) == candidate_hash, key + " candidate reconstruction mismatch")
        require([k for k in H0 if H0[k] != child[k]] == decision["components"], key + " diff mismatch")
        identity = (arm, decision["iteration"], candidate_hash)
        require(identity not in candidates, "Duplicate candidate counted as distinct")
        candidates.add(identity)
        train = indexed[(arm, candidate_hash, "train")]
        dev = indexed[(arm, candidate_hash, "dev")]
        require(len(train) == len(dev) == 5, "Candidate count mismatch")
        ctrain, cdev = summary(train), summary(dev)
        equal_summary(ctrain, decision["train"], key + " train")
        equal_summary(cdev, decision["dev"], key + " dev")
        retained = retention(baseline_dev, dev)
        require(retained == decision["regression"], key + " regression mismatch")
        if ctrain["success"] < ptrain["success"]:
            reason = "training_regression"
        elif summary(train + dev)["mean_tokens"] > 1.10 * baseline_cost:
            reason = "cost_cap"
        elif not (ctrain["success"] > ptrain["success"] or ctrain["mean_tokens"] <= .95 * ptrain["mean_tokens"]):
            reason = "no_training_improvement"
        else:
            gate_entries.append(key)
            ok = cdev["success"] >= pdev["success"] if arm in "BC" else (
                retained["previously_solved"] > 0 and retained["lost"] == 0)
            reason = "eligible" if ok else "development_gate"
        require(reason == decision["reason"] and decision["eligible"] == (reason == "eligible"),
                key + " independently recomputed gate mismatch")
        if reason == "eligible":
            # Runtime token-size tie-break cannot be independently tokenized here.
            # Retain ties for a conservative selection-membership check below.
            qualified[arm].append(((-ctrain["success"], ctrain["mean_tokens"]), candidate_hash))

    diagnoses = state["diagnoses"]
    require(set(diagnoses) <= {k for k in EXPECTED_KEYS if k[0] in "CDE"}, "Unexpected diagnosis slot")
    for key, diagnosis in diagnoses.items():
        require(diagnosis["parent_hash"] == digest(H0), key + " diagnosis parent mismatch")
        require(isinstance(diagnosis["text"], str) and isinstance(diagnosis["status"], str), "Missing raw diagnosis")
        require(diagnosis_from_raw(diagnosis["text"]) == (diagnosis["failure_class"], diagnosis["status"]),
                key + " diagnosis parsing mismatch")
        if profile in {"enum", "staged"}:
            require(diagnosis["decoder"] == diagnosis["usage"]["decoder"] == "finite-json-enum-v1",
                    key + " classifier decoder mismatch")
            require(diagnosis["status"] in {"valid", "abstained"}, key + " finite-language violation")
    for key, proposal in state["proposals"].items():
        require(key in EXPECTED_KEYS and proposal["parent_hash"] == digest(H0), "Proposal parent mismatch")

    calls = [json.loads(line) for line in members["model_calls.jsonl"].splitlines() if line.strip()]
    scopes = defaultdict(lambda: {"calls": 0, "input_tokens": 0, "output_tokens": 0, "seconds": 0})
    for call in calls:
        require(call["backend"] == "huggingface-local", "Non-HF call")
        for field in ("input_tokens", "output_tokens", "seconds"):
            require(isinstance(call[field], (int, float)) and math.isfinite(call[field]) and call[field] >= 0,
                    "Invalid metering value")
            scopes[call["scope"]][field] += call[field]
        scopes[call["scope"]]["calls"] += 1
    for scope, count in state["optimization_tokens_by_scope"].items():
        require(scopes[scope]["input_tokens"] + scopes[scope]["output_tokens"] == count,
                scope + " search-token mismatch")
    phase_counts = {}
    if profile == "staged":
        phases, phase_counts = audit_stages(state, baseline_train)
        attributed = [event["usage"] for row in episodes for event in row["model_events"]]
        attributed += [d["usage"] for d in diagnoses.values()] + phases
        require(Counter(canonical(c) for c in attributed) == Counter(canonical(c) for c in calls),
                "Completed ledger calls do not match exact episode/diagnosis/stage attribution")
        attributed_tokens = sum(c["input_tokens"] + c["output_tokens"] for c in attributed)
    else:
        attributed_tokens = sum(r["input_tokens"] + r["output_tokens"] for r in episodes)
        attributed_tokens += sum(r["usage"]["input_tokens"] + r["usage"]["output_tokens"]
                                 for r in list(diagnoses.values()) + list(state["proposals"].values()))
    ledger_tokens = sum(r["input_tokens"] + r["output_tokens"] for r in calls)
    require(attributed_tokens == ledger_tokens, "Completed call tokens not fully attributable")
    for arm in "BCDE":
        pool = qualified[arm]
        if not pool or state["arms"][arm].get("stop_reason") == "search_token_ceiling":
            require(hashes[arm] == digest(H0), arm + " promoted without an eligible completed search")
        else:
            best = min(rank for rank, _ in pool)
            require(hashes[arm] in {h for rank, h in pool if rank == best}, arm + " selection violates primary ordering")

    outcomes, reported = read("test_outcomes.json"), read("test_summary.json")
    require(reported["freeze_hash"] == state["freeze_hash"] == read("test_opened.json")["freeze_hash"],
            "Final test freeze mismatch")
    results = {}
    for arm in "ABCDE":
        rows = outcomes[arm]
        require(len(rows) == 10, "Final-test count mismatch")
        archived = indexed[("test-" + arm, hashes[arm], "test")]
        require(sorted(rows, key=lambda r: r["task_id"]) == sorted(archived, key=lambda r: r["task_id"]),
                arm + " final-test episode mismatch")
        values = summary(rows)
        equal_summary(values, reported["arms"][arm], arm + " test")
        reg = retention(outcomes["A"], rows)
        require(reg == reported["arms"][arm]["anchor_regression"], arm + " final regression mismatch")
        require(state["optimization_tokens_by_scope"].get(arm, 0) == reported["arms"][arm]["search_tokens"],
                arm + " reported search tokens mismatch")
        results[arm] = {**values, "solved": sum(r["success"] for r in rows), "anchor_regression": reg,
                        "promoted": hashes[arm] != hashes["A"], "harness_sha256": hashes[arm],
                        "search_tokens": state["optimization_tokens_by_scope"].get(arm, 0)}
    directed_gate_entries = [k for k in gate_entries if k[0] in "CDE"]
    all_slots = set(decisions) == EXPECTED_KEYS
    feasible = all_slots and len(candidates) >= 6 and bool(directed_gate_entries) and pdev["success"] > 0
    preflight = [json.loads(line) for line in members["preflight/model_calls.jsonl"].splitlines() if line.strip()]
    require(parse_object(read("preflight/generation.json")["text"]).get("ok") is True, "Preflight not passed")
    return {
        "audit": "passed", "scope": profile + " exploratory feasibility pilot; no inferential conclusions",
        "archive_sha256": hashlib.sha256(blob).hexdigest(), "source_zip_sha256": source_sha,
        "freeze_hash": state["freeze_hash"], "model": model, "baseline": state["baseline"],
        "scheduled_slots": 12, "recorded_slots": len(decisions), "missing_slots": sorted(EXPECTED_KEYS - set(decisions)),
        "diagnosis_statuses": dict(Counter(d["status"] for d in diagnoses.values())),
        "diagnosis_classes": dict(Counter(d["failure_class"] for d in diagnoses.values())),
        "proposals_generated": len(state["proposals"]), "distinct_evaluated_candidates": len(candidates),
        "globally_distinct_candidate_hashes": len({item[2] for item in candidates}),
        "proposal_abstentions": sum(p.get("status") == "abstained" for p in state["proposals"].values()),
        "proposal_phase_calls": phase_counts,
        "decision_reasons": dict(Counter(d["reason"] for d in decisions.values())),
        "development_gate_entries": gate_entries, "directed_development_gate_entries": directed_gate_entries,
        "feasibility_threshold_met": feasible, "final_test": results, "episodes": len(episodes),
        "completed_model_calls": len(calls), "completed_call_tokens": ledger_tokens,
        "completed_generation_seconds": sum(r["seconds"] for r in calls), "usage_by_scope": dict(scopes),
        "preflight": {"calls": len(preflight),
                      "tokens": sum(r["input_tokens"] + r["output_tokens"] for r in preflight),
                      "seconds": sum(r["seconds"] for r in preflight)},
        "cost_scope_note": "Preflight recorded separately; excludes setup/load time and any interrupted in-flight call.",
        "limitations": ["One model, one seed, five template families; pilot not main study.",
                        "No causal comparison with the 20 September smoke.",
                        "Schema-validity recorded by frozen runtime; this audit independently checks gates and metering, not tokenizer-level edit diffs or token-size tie-breaks."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--profile", choices=("contract", "enum", "staged"), default="contract")
    parser.add_argument("--expected-source-sha", help="Independently recorded prospective source ZIP SHA-256")
    args = parser.parse_args()
    result = audit(args.archive, args.profile, args.expected_source_sha)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered)
    print(rendered, end="")


if __name__ == "__main__":
    main()
