#!/usr/bin/env python3
"""Read-only screen audit: no archived code execution and no model inference."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import zipfile
from regrade_pilot import canonical_hash as digest, fixtures, regrade

SOURCE_SHA="812358c1c99d0c0a800c577fa937a87491a332e5267f6445b388144656b5c300"
SMALL="989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
LARGE="a09a35458c702b33eeacc393d103063234e8bc28"
H0={"system_prompt":"Complete the user's task using available tools. Be concise.",
    "tool_policy":"standard","context_policy":"recent","verification_policy":"none",
    "recovery_policy":0,"memory_policy":"none"}
PHASES=["baseline","propose-small","propose-large","evaluate"]


def summary(rows):
    return {"n":len(rows),"success":sum(r["success"] for r in rows)/len(rows),
        "mean_tokens":sum(r["input_tokens"]+r["output_tokens"] for r in rows)/len(rows)}


def stability(rows):
    return [{k:r[k] for k in ("task_id","success","termination_reason","answer","input_tokens","output_tokens")}
            | {"text":[e["text"] for e in r["model_events"]]} for r in rows]


def audit(path):
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None or len(z.namelist())!=len(set(z.namelist())):
            raise ValueError("Corrupt or duplicate archive members")
        read=lambda name:json.loads(z.read(name))
        raw=z.read("source.zip")
        assert hashlib.sha256(raw).hexdigest()==SOURCE_SHA
        freeze=read("freeze.json")
        config=freeze["config"]
        assert config["stage"]=="training_only_proposer_screen_v1"
        assert config["dataset_seed"]==92517 and config["train_tasks"]==10
        assert config["seed"]==20260925 and config["slots"]==3
        assert freeze["config_sha256"]==digest(config)
        with zipfile.ZipFile(io.BytesIO(raw)) as source:
            runtime={n[5:]:source.read(n).decode() for n in source.namelist() if
                (n.startswith("roho/roho/") and n.endswith(".py") and n.count("/")==2) or
                n in ["roho/PROPOSER_SCREEN_PROTOCOL.md","roho/requirements-kaggle.txt","roho/requirements-proposer-screen.txt"]}
        assert digest(runtime)==freeze["source_sha256"]
        tasks=fixtures("train",10,92517)
        assert digest(tasks)==freeze["train_sha256"]
        task_map={t["task_id"]:t for t in tasks}
        events=[json.loads(line) for line in z.read("reservations.jsonl").splitlines()] if "reservations.jsonl" in z.namelist() else []
        pending,complete,reservations={}, {}, {}
        charged=actual=0
        head=None
        role_costs={}
        for e in events:
            clean={k:v for k,v in e.items() if k!="hash"}
            assert digest(clean)==e["hash"] and e["previous"]==head
            assert e["ceiling"]==250000
            call=e["call"]
            if e["kind"]=="reserve":
                assert not pending and call==len(reservations)
                assert type(e["input_tokens"]) is int and e["input_tokens"]>=0
                assert type(e["max_new_tokens"]) is int and e["max_new_tokens"]>0
                assert e["role"] in PHASES
                assert e["request_sha256"]==digest({"messages":e["messages"],"seed":e["seed"],"temperature":e["temperature"],"choices":e["choices"]})
                charged+=e["input_tokens"]+e["max_new_tokens"]
                assert charged<=250000
                pending[call]=reservations[call]=e
            else:
                assert e["kind"]=="complete" and call in pending and call not in complete
                r=pending.pop(call)
                assert type(e["output_tokens"]) is int and 0<=e["output_tokens"]<=r["max_new_tokens"]
                assert math.isfinite(e["seconds"]) and e["seconds"]>=0
                assert e["text_sha256"]==digest(e["text"])
                if r["choices"] is not None:
                    assert e["text"] in r["choices"]
                tokens=r["input_tokens"]+e["output_tokens"]
                actual+=tokens
                charged-=r["max_new_tokens"]-e["output_tokens"]
                role_costs[r["role"]]=role_costs.get(r["role"],0)+tokens
                complete[call]=e
            head=e["hash"]
        referenced=set()
        def call_check(record,messages=None):
            usage=record["usage"]
            call=usage["call"]
            assert call not in referenced
            referenced.add(call)
            r,c=reservations[call],complete[call]
            assert usage["input_tokens"]==r["input_tokens"] and usage["output_tokens"]==c["output_tokens"]
            assert record["text"]==c["text"] and usage["ledger_sha256"]==c["hash"]
            if messages is not None:
                assert r["messages"]==messages
        phase_status=read("phase-status.json")
        assert [p["phase"] for p in phase_status]==PHASES[:len(phase_status)]
        finished=len(phase_status)==4 and all(p.get("status")=="completed" for p in phase_status)
        episodes=0
        batches={}
        for name in z.namelist():
            if "/" not in name and name.endswith(".json") and (name in
                ("baseline-first.json","baseline-repeat.json","baseline-reload.json") or name.startswith("candidate-propose-")):
                rows=read(name)
                assert len({r["task_id"] for r in rows})==len(rows)<=10
                if finished:
                    assert {r["task_id"] for r in rows}==set(task_map)
                for row in rows:
                    regrade(row,task_map[row["task_id"]])
                    for event in row["model_events"]:
                        call_check(event,event["messages"])
                episodes+=len(rows)
                batches[name]=rows
        slots=[]
        forward_diagnostics=[]
        valid_proposals={}
        for phase in PHASES:
            model_name=phase+"/model.json"
            if finished:
                assert model_name in z.namelist() and phase+"/preflight.json" in z.namelist()
            if model_name in z.namelist():
                model=read(model_name)
                assert model["revision"]==(LARGE if phase=="propose-large" else SMALL)
                assert model["model_id"]==("Qwen/Qwen2.5-7B-Instruct" if phase=="propose-large" else "Qwen/Qwen2.5-1.5B-Instruct")
                if phase=="propose-large":
                    q=model["quantization"]
                    assert q["bnb_4bit_quant_type"]=="nf4" and q["bnb_4bit_use_double_quant"]
                    assert q["bnb_4bit_compute_dtype"]=="float32"
                else:
                    assert model["dtype"]=="float32"
            if phase+"/preflight.json" in z.namelist():
                probe=read(phase+"/preflight.json")
                if "usage" in probe:
                    call_check(probe)
                    # The forward probe used the exact same tokenized messages as
                    # the following preflight generation. It is not in the ledger.
                    forward_diagnostics.append({"phase":phase,"input_tokens":probe["usage"]["input_tokens"],
                        "seconds":probe["forward_seconds"],"metering":"separate; not reserved"})
                if finished:
                    assert probe["finite_logits"] and probe["sane"]
            proposal_name=phase+"-proposals.json"
            if proposal_name not in z.namelist():
                continue
            proposals=read(proposal_name)
            if finished:
                assert [r["slot"] for r in proposals]==[0,1,2]
            seen=set()
            for r in proposals:
                assert r["parent_sha256"]==digest(H0) and r["configuration"]==phase
                if "diagnosis" in r:
                    call_check(r["diagnosis"],r["diagnosis"]["messages"])
                    assert json.loads(r["diagnosis"]["text"])=={"failure_class":r["diagnosis"]["label"]}
                for stage in r["stages"].get("calls",{}).values():
                    call_check(stage,stage["messages"])
                if r.get("status")=="valid":
                    proposal=json.loads(r["proposal"]["text"])
                    candidate={**H0,**proposal["changes"]}
                    assert candidate==r["candidate"] and digest(candidate)==r["candidate_sha256"]
                    assert r["components"]==[k for k in H0 if H0[k]!=candidate[k]]
                    assert digest(candidate) not in seen
                    seen.add(digest(candidate))
                    valid_proposals[(phase,r["slot"])]=r
                    calls=r["stages"]["calls"]
                    assert proposal["hypothesis"]==calls["hypothesis"]["text"]
                    plan=json.loads(calls["plan"]["text"])["changes"]
                    if "system_prompt" in plan:
                        assert plan["system_prompt"] is None
                        plan["system_prompt"]=calls["prompt"]["text"]
                    assert proposal["changes"]==plan
                    if "system_prompt" in proposal["changes"]:
                        assert proposal["changes"]["system_prompt"]==calls["prompt"]["text"]
                slots.append({"configuration":phase,"slot":r["slot"],"status":r.get("status","partial"),
                    "diagnosis":r.get("diagnosis",{}).get("label"),"candidate_sha256":r.get("candidate_sha256")})
        if finished:
            assert not pending and referenced==set(complete)
            assert stability(batches["baseline-first.json"])==stability(batches["baseline-repeat.json"])==stability(batches["baseline-reload.json"])
            result=read("screen-summary.json")
            assert result["promotions"]==0 and result["development_or_test_opened"] is False
            assert result["completed_tokens"]==actual==charged
            assert result["baseline"]==summary(batches["baseline-first.json"])
            assert len(result["candidate_results"])==sum(s["status"]=="valid" for s in slots)
            parent=batches["baseline-first.json"]
            expected_evidence=[{"task_id":r["task_id"],"prompt":task_map[r["task_id"]]["prompt"],
                "termination_reason":r["termination_reason"],"events":json.dumps(r["events"][-4:],
                    sort_keys=True,ensure_ascii=True,separators=(",",":"))[:1800]}
                for r in parent if not r["success"]][:3]
            assert read("training-evidence.json")==expected_evidence
            p=summary(parent)
            for r in result["candidate_results"]:
                child=batches[f"candidate-{r['configuration']}-{r['slot']}.json"]
                proposed=valid_proposals[(r["configuration"],r["slot"])]
                assert r["candidate_sha256"]==proposed["candidate_sha256"]
                assert all(row["harness_sha256"]==r["candidate_sha256"] for row in child)
                c=summary(child)
                assert r["training"]==c
                matched={row["task_id"]:row for row in child}
                solved=sum(row["success"] for row in parent)
                lost=sum(row["success"] and not matched[row["task_id"]]["success"] for row in parent)
                assert r["training_losses"]=={"lost":lost,"previously_solved":solved,"rate":lost/solved if solved else None}
                activations={"system_prompt":"initial_prompt","tool_policy":"tool_order",
                    "context_policy":"history_selection","memory_policy":"memory_injected",
                    "verification_policy":"artifact_verification","recovery_policy":"recovery_continued"}
                active=sorted(k for k in proposed["components"] if any(
                    e["event"]==activations[k] and (k!="tool_policy" or e["differs_from_standard"])
                    for row in child for e in row["activation_events"]))
                assert r["activated_components"]==active
                useful=c["success"]>=p["success"] and c["mean_tokens"]<=1.10*p["mean_tokens"] and (c["success"]>p["success"] or c["mean_tokens"]<=.95*p["mean_tokens"])
                assert r["training_useful"]==useful
                assert r["feasibility_signal"]==(useful and bool(r["activated_components"]))
            signals={label:any(r["feasibility_signal"] for r in result["candidate_results"] if r["configuration"]==label) for label in PHASES[1:3]}
            assert result["feasibility_by_configuration"]==signals
        else:
            result=None
    return {"audit":"passed_completed" if finished else "passed_partial_only",
        "archive_sha256":hashlib.sha256(Path(path).read_bytes()).hexdigest(),"source_sha256":SOURCE_SHA,
        "phases":phase_status,"episodes_regraded":episodes,"completed_calls":len(complete),
        "completed_tokens":actual,"conservative_charged_tokens":charged,"unfinished_calls":list(pending),
        "unattributed_completed_calls":sorted(set(complete)-referenced),"tokens_by_role":role_costs,
        "forward_only_diagnostics":forward_diagnostics,
        "known_forward_input_tokens_outside_ledger":sum(r["input_tokens"] for r in forward_diagnostics),
        "slots":slots,"summary":result,
        "limits":"Training-only synthetic screen. Forward-only preflight diagnostic work is outside the generation reservation ledger; timing and reconstructable input counts are reported separately. Shared fixture specification; not independent benchmark design, full tool replay, generalization, gate efficacy or trace authenticity."}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    text=json.dumps(audit(args.archive),indent=2)+'\n'
    if args.out:
        args.out.write_text(text)
    print(text,end='')
