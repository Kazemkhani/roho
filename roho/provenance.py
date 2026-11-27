"""Frozen-design bindings for the prospective main analysis.

Hashes detect inconsistency relative to a separately retained pre-test freeze.
They do not authenticate experiments, establish review, or stop a trusted host
from fabricating an entire internally consistent record. No main freeze is made
by importing this module; tests use explicitly labeled software fixtures.
"""
import hashlib
import json
import math
import re

VERSION = "roho-final-freeze-v1"
IDENTITY_FIELDS = ("runtime_source_sha256", "evaluator_sha256", "model_manifest_sha256")
MANIFEST_FIELDS = {"version","stage","study_id",*IDENTITY_FIELDS,"analysis_sha256",
                   "protocol_sha256","benchmark_review_sha256","arms","search_seeds",
                   "attempt_seeds","final_harness_sha256","test_tasks","analysis"}
ROW_FIELDS = {"arm","search_seed","attempt_seed","task_id","template_group","family",
              "split","success","input_tokens","output_tokens","freeze_sha256",
              "harness_sha256","task_sha256",*IDENTITY_FIELDS}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def strict_loads(text):
    def pairs(items):
        result={}
        for key,value in items:
            require(key not in result,"Duplicate JSON key")
            result[key]=value
        return result
    def constant(value):
        raise ValueError("Nonfinite JSON number")
    return json.loads(text,object_pairs_hook=pairs,parse_constant=constant)


def hash_text(value, field):
    require(isinstance(value,str) and re.fullmatch(r"[0-9a-f]{64}",value) is not None,
            "Expected SHA-256: "+field)


def unique_integers(values, field):
    require(isinstance(values,list) and values and all(type(v) is int and v>=0 for v in values),
            "Expected nonnegative integer list: "+field)
    require(values==sorted(set(values)),"Expected sorted unique values: "+field)


def validate_manifest(manifest):
    require(isinstance(manifest,dict) and set(manifest)==MANIFEST_FIELDS,"Unexpected manifest fields")
    require(manifest["version"]==VERSION,"Unsupported freeze version")
    require(manifest["stage"] in ("main","software_fixture"),"Invalid study stage")
    require(isinstance(manifest["study_id"],str) and 0<len(manifest["study_id"])<=160,"Invalid study id")
    for field in (*IDENTITY_FIELDS,"analysis_sha256","protocol_sha256","benchmark_review_sha256"):
        hash_text(manifest[field],field)
    arms=manifest["arms"]
    require(isinstance(arms,list) and all(isinstance(arm,str) for arm in arms)
            and arms==sorted(set(arms)) and {"A","C","D"}<=set(arms)
            and set(arms)<=set("ABCDEF"),"Invalid prespecified arms")
    unique_integers(manifest["search_seeds"],"search_seeds")
    seed_keys={str(seed) for seed in manifest["search_seeds"]}
    for field in ("attempt_seeds","final_harness_sha256"):
        require(isinstance(manifest[field],dict) and set(manifest[field])==seed_keys,
                "Seed coverage mismatch: "+field)
    repeat_counts=set()
    for seed in seed_keys:
        attempts=manifest["attempt_seeds"][seed]
        unique_integers(attempts,"attempt_seeds")
        repeat_counts.add(len(attempts))
        harnesses=manifest["final_harness_sha256"][seed]
        require(isinstance(harnesses,dict) and set(harnesses)==set(arms),"Frozen harness arm coverage mismatch")
        for arm,sha in harnesses.items():
            hash_text(sha,"harness:"+arm)
    require(len(repeat_counts)==1,"Repeat count differs across search seeds")
    require(len({manifest["final_harness_sha256"][s]["A"] for s in seed_keys})==1,
            "H0 identity differs across seeds")
    tasks=manifest["test_tasks"]
    require(isinstance(tasks,list) and tasks,"No frozen test task identities")
    task_ids,groups=set(),{}
    for task in tasks:
        require(isinstance(task,dict) and set(task)=={"task_id","family","template_group","task_sha256"},
                "Unexpected task-identity fields")
        for field in ("task_id","family","template_group"):
            require(isinstance(task[field],str) and bool(task[field]),"Invalid task identity")
        require(task["task_id"] not in task_ids,"Duplicate frozen task id")
        task_ids.add(task["task_id"])
        group,family=task["template_group"],task["family"]
        require(group not in groups or groups[group]==family,"Frozen group crosses families")
        groups[group]=family
        hash_text(task["task_sha256"],"task_sha256")
    require([t["task_id"] for t in tasks]==sorted(task_ids),"Frozen tasks must be sorted")
    config=manifest["analysis"]
    require(isinstance(config,dict) and set(config)=={"bootstrap_replicates","bootstrap_seed",
            "success_noninferiority_margin","max_token_ratio","interval"},"Unexpected analysis settings")
    require(type(config["bootstrap_replicates"]) is int and config["bootstrap_replicates"]>=100,
            "Invalid bootstrap replicate count")
    require(type(config["bootstrap_seed"]) is int and config["bootstrap_seed"]>=0,"Invalid bootstrap seed")
    for name in ("success_noninferiority_margin","max_token_ratio"):
        value=config[name]
        require(type(value) in (int,float) and math.isfinite(value),"Invalid numeric analysis setting")
    require(0<=config["success_noninferiority_margin"]<1 and config["max_token_ratio"]>0,
            "Invalid prespecified margins")
    require(config["interval"]=="paired_family_cluster_percentile_95","Unsupported interval method")
    if manifest["stage"]=="main":
        require(config["bootstrap_replicates"]>=10000,"Main analysis requires at least 10,000 replicates")
    return digest(manifest)


def verify_rows(rows, manifest, expected_freeze_sha256, actual_analysis_sha256=None):
    """Require exact frozen task × arm × seed × repeat coverage; no silent dropping."""
    hash_text(expected_freeze_sha256,"expected_freeze_sha256")
    freeze=validate_manifest(manifest)
    require(freeze==expected_freeze_sha256,"Manifest does not match independently retained freeze hash")
    if actual_analysis_sha256 is not None:
        hash_text(actual_analysis_sha256,"actual_analysis_sha256")
        require(actual_analysis_sha256==manifest["analysis_sha256"],"Analysis source changed since freeze")
    require(isinstance(rows,list) and rows,"No final records")
    tasks={t["task_id"]:t for t in manifest["test_tasks"]}
    expected={(seed,arm,task_id,attempt) for seed in manifest["search_seeds"] for arm in manifest["arms"]
              for task_id in tasks for attempt in manifest["attempt_seeds"][str(seed)]}
    seen=set()
    for row in rows:
        require(isinstance(row,dict) and set(row)==ROW_FIELDS,"Unexpected final-record fields")
        for field in ("search_seed","attempt_seed","input_tokens","output_tokens"):
            require(type(row[field]) is int and row[field]>=0,"Invalid integer: "+field)
        require(type(row["success"]) is bool,"Success must be boolean")
        require(row["split"]=="test","Only test records can enter final analysis")
        for field in ("arm","task_id","family","template_group"):
            require(isinstance(row[field],str),"Invalid final-record identity")
        unit=(row["search_seed"],row["arm"],row["task_id"],row["attempt_seed"])
        require(unit in expected,"Record outside frozen coverage")
        require(unit not in seen,"Duplicate final task-attempt record")
        seen.add(unit)
        require(row["freeze_sha256"]==freeze,"Record freeze mismatch")
        for field in IDENTITY_FIELDS:
            require(row[field]==manifest[field],"Record identity mismatch: "+field)
        require(row["harness_sha256"]==manifest["final_harness_sha256"][str(row["search_seed"])][row["arm"]],
                "Record harness identity mismatch")
        for field in ("family","template_group","task_sha256"):
            require(row[field]==tasks[row["task_id"]][field],"Record task identity mismatch: "+field)
    require(seen==expected,"Missing prespecified task/arm/seed/attempt records")
    ordered=sorted(rows,key=lambda r:(r["search_seed"],r["arm"],r["task_id"],r["attempt_seed"]))
    return {"status":"frozen_identity_and_coverage_verified","stage":manifest["stage"],
            "freeze_sha256":freeze,"canonical_records_sha256":digest(ordered),"records":len(rows),
            "limit":"Content/coverage consistency only; not experiment authenticity, independent review or custody proof."}


def seal_batch(rows, manifest, expected_freeze_sha256, actual_analysis_sha256=None):
    receipt=verify_rows(rows,manifest,expected_freeze_sha256,actual_analysis_sha256)
    return {"version":"roho-final-batch-v1","freeze_sha256":receipt["freeze_sha256"],
            "canonical_records_sha256":receipt["canonical_records_sha256"],"records":receipt["records"]}


def verify_batch(rows, manifest, expected_freeze_sha256, seal, actual_analysis_sha256=None):
    expected=seal_batch(rows,manifest,expected_freeze_sha256,actual_analysis_sha256)
    require(isinstance(seal,dict) and seal==expected,"Final batch differs from its retained collection seal")
    return verify_rows(rows,manifest,expected_freeze_sha256,actual_analysis_sha256)
