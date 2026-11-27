"""Prospectively bounded training-only proposer screen; no final-test endpoint."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from .agent import episode
from .backend import Backend, HFBackend
from .benchmark import make_tasks, dataset_hash
from .common import canonical, digest, read_json, write_json, parse_object
from .experiment import training_evidence
from .harness import H0, MASKS, apply_candidate, operator_contract, summarize, lost_successes
from .prompts import classifier_messages, parse_diagnosis
from .proposal import staged_proposal
from .reserved_backend import ReservationLedger, ReservedBackend

ROOT = Path(__file__).resolve().parents[1]
SMALL = ("Qwen/Qwen2.5-1.5B-Instruct", "989aa7980e4cf806f80c7fef2b1adb7bc71aa306")
LARGE = ("Qwen/Qwen2.5-7B-Instruct", "a09a35458c702b33eeacc393d103063234e8bc28")
CONFIG = {"stage":"training_only_proposer_screen_v1", "seed":20260925,
    "dataset_seed":92517, "train_tasks":10, "slots":3, "component_budget":3,
    "max_steps":6,"max_new_tokens":192,"max_context":8192,"history_pairs":2,
    "task_seconds":120,"global_token_ceiling":250000,"phase_seconds":1200,
    "small_model":SMALL,"large_model":LARGE,"large_quantization":"nf4-double-float32",
    "operator_profile":"effective-v2","proposer":"staged-plan-v1"}
PHASES = ("baseline", "propose-small", "propose-large", "evaluate")


def source_identity():
    paths = sorted((ROOT / "roho").glob("*.py")) + [ROOT / "PROPOSER_SCREEN_PROTOCOL.md",
        ROOT / "requirements-kaggle.txt", ROOT / "requirements-proposer-screen.txt"]
    return digest({str(p.relative_to(ROOT)):p.read_text() for p in paths})


class QuantizedProposer(HFBackend):
    kind = "huggingface-local-nf4-float32"

    def __init__(self, root):
        Backend.__init__(self, root)
        import torch
        import transformers
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        from huggingface_hub import model_info
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA required")
        self.torch, self.max_context = torch, CONFIG["max_context"]
        self.revision = model_info(LARGE[0], revision=LARGE[1]).sha
        if self.revision != LARGE[1]:
            raise RuntimeError("Pinned model identity mismatch")
        self.tokenizer = AutoTokenizer.from_pretrained(LARGE[0],revision=self.revision,trust_remote_code=False)
        quant = BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float32)
        self.model = AutoModelForCausalLM.from_pretrained(LARGE[0],revision=self.revision,
            dtype=torch.float32,quantization_config=quant,device_map={"":0},
            trust_remote_code=False,use_safetensors=True,attn_implementation="eager").eval()
        write_json(Path(root)/"model.json",{"model_id":LARGE[0],"revision":self.revision,
            "quantization":quant.to_dict(),"torch":torch.__version__,"transformers":transformers.__version__,
            "gpu":torch.cuda.get_device_name(0),"device":"cuda:0","max_context":self.max_context,
            "memory_footprint_bytes":self.model.get_memory_footprint()})


def training_useful(parent, child):
    """Training-only screen predicate, deliberately not eligible() or promotion."""
    lost_successes(parent,child)
    p,c=summarize(parent),summarize(child)
    if c["success"] < p["success"]:
        return False,"training_regression"
    if c["mean_tokens"] > 1.10*p["mean_tokens"]:
        return False,"training_cost_cap"
    if not (c["success"] > p["success"] or c["mean_tokens"] <= .95*p["mean_tokens"]):
        return False,"no_training_improvement"
    return True,"training_useful_only"


def stability_signature(rows):
    return digest([{k:r[k] for k in ("task_id","success","termination_reason","answer","input_tokens","output_tokens")}
        | {"generations":[e["text"] for e in r["model_events"]]} for r in rows])


def activated(components, rows):
    names={"system_prompt":"initial_prompt","tool_policy":"tool_order",
        "context_policy":"history_selection","memory_policy":"memory_injected",
        "verification_policy":"artifact_verification","recovery_policy":"recovery_continued"}
    return sorted(k for k in components if any(e["event"]==names[k] and
        (k!="tool_policy" or e["differs_from_standard"]) for r in rows for e in r["activation_events"]))


def make_backend(root, phase, ledger):
    model_root=root/phase
    model_root.mkdir(exist_ok=False)
    inner=QuantizedProposer(model_root) if phase=="propose-large" else HFBackend(
        model_root,*SMALL,CONFIG["max_context"])
    return ReservedBackend(inner,ledger,phase)


def preflight(backend, root, phase):
    torch=backend.inner.torch
    messages=[{"role":"system","content":"Return only valid JSON, no prose."},
              {"role":"user","content":"What is 1 + 1? Reply as {\"answer\":2}."}]
    ids=torch.tensor([backend.inner.tokens(messages)],device="cuda:0")
    # Forward-only numerical diagnostics do not generate tokens; timing is separate.
    start=time.monotonic()
    with torch.inference_mode():
        finite=bool(torch.isfinite(backend.inner.model(input_ids=ids,
            attention_mask=torch.ones_like(ids)).logits[:,-1,:]).all().item())
    forward_seconds=time.monotonic()-start
    if not finite:
        write_json(root/phase/"preflight.json",{"finite_logits":False,"forward_seconds":forward_seconds})
        raise RuntimeError("Non-finite preflight logits")
    text,usage=backend.complete(messages,32,CONFIG["seed"])
    try:
        sane=parse_object(text)=={"answer":2}
    except (ValueError,TypeError):
        sane=False
    write_json(root/phase/"preflight.json",{"finite_logits":finite,"sane":sane,"text":text,
        "usage":usage,"forward_seconds":forward_seconds,"max_memory_allocated":torch.cuda.max_memory_allocated(0),
        "total_memory":torch.cuda.get_device_properties(0).total_memory})
    if not sane:
        raise RuntimeError("Generation-integrity preflight failed; no retry")


def evaluate_batch(root, name, harness, tasks, backend):
    rows=[]
    for task in tasks:
        seed=int(digest([CONFIG["seed"],task.task_id])[:8],16)
        row=episode(task,harness,backend,CONFIG,seed)
        row.update(harness_sha256=digest(harness),phase=name,attempt_seed=seed)
        rows.append(row)
        write_json(root/(name+".json"),rows)
        print(name, task.task_id, row["success"], flush=True)
    return rows


def run_phase(root, phase):
    freeze=read_json(root/"freeze.json")
    if freeze["source_sha256"] != source_identity() or freeze["config_sha256"] != digest(CONFIG):
        raise RuntimeError("Frozen screen source/config changed")
    tasks=make_tasks("train",CONFIG["train_tasks"],CONFIG["dataset_seed"])
    if dataset_hash(tasks)!=freeze["train_sha256"]:
        raise RuntimeError("Training fixtures changed")
    ledger=ReservationLedger(root/"reservations.jsonl",CONFIG["global_token_ceiling"])
    if ledger.pending:
        raise RuntimeError("Unfinished model call; cannot continue")
    backend=make_backend(root,phase,ledger)
    preflight(backend,root,phase)
    if phase=="baseline":
        first=evaluate_batch(root,"baseline-first",H0,tasks,backend)
        repeat=evaluate_batch(root,"baseline-repeat",H0,tasks,backend)
        stable=stability_signature(first)==stability_signature(repeat)
        informative=0 < sum(r["success"] for r in first) < len(tasks)
        write_json(root/"baseline-check.json",{"stable":stable,"informative":informative,
            "first":summarize(first),"repeat":summarize(repeat)})
        if not stable or not informative:
            raise RuntimeError("Baseline is unstable or uninformative; no candidate screening")
        write_json(root/"training-evidence.json",training_evidence(tasks,first))
    elif phase.startswith("propose-"):
        from transformers import AutoTokenizer
        validator=AutoTokenizer.from_pretrained(*SMALL[:1],revision=SMALL[1],trust_remote_code=False)
        encode=lambda text:validator.encode(text,add_special_tokens=False)
        evidence=read_json(root/"training-evidence.json")
        _,masks=operator_contract("effective-v2")
        rows=[]
        for slot in range(CONFIG["slots"]):
            row={"configuration":phase,"slot":slot,"parent_sha256":digest(H0),"stages":{}}
            rows.append(row)
            def checkpoint():
                write_json(root/(phase+"-proposals.json"),rows)
            seed=CONFIG["seed"]+slot
            messages=classifier_messages(evidence)
            text,usage=backend.complete(messages,96,seed,
                choices=[canonical({"failure_class":label}) for label in sorted(MASKS)])
            diagnosis,status=parse_diagnosis(text)
            row["diagnosis"]={"text":text,"label":diagnosis,"status":status,"usage":usage,"messages":messages}
            checkpoint()
            if diagnosis=="unknown":
                row["status"]="diagnosis_"+status
                checkpoint()
                continue
            proposal=staged_proposal(H0,evidence,masks[diagnosis],3,slot,diagnosis,backend,seed,row["stages"],checkpoint)
            row["proposal"]=proposal
            if proposal["status"]=="abstained":
                row["status"]="proposal_abstained"
            else:
                try:
                    candidate,components=apply_candidate(H0,parse_object(proposal["text"]),"C",diagnosis,encode,"effective-v2")
                    candidate_sha=digest(candidate)
                    if any(r.get("candidate_sha256")==candidate_sha for r in rows[:-1]):
                        row["status"]="duplicate_candidate"
                    else:
                        row.update(status="valid",candidate=candidate,candidate_sha256=candidate_sha,components=components)
                except (ValueError,TypeError,KeyError) as exc:
                    row.update(status="invalid_proposal",reason=str(exc))
            checkpoint()
            print(phase,slot,row["status"],flush=True)
    elif phase=="evaluate":
        parent=read_json(root/"baseline-first.json")
        reload=evaluate_batch(root,"baseline-reload",H0,tasks,backend)
        stable=stability_signature(parent)==stability_signature(reload)
        write_json(root/"reload-check.json",{"stable":stable,"summary":summarize(reload)})
        if not stable:
            raise RuntimeError("Reloaded task baseline differs; candidate judgment aborted")
        outcomes=[]
        for label in ("propose-small","propose-large"):
            for proposed in read_json(root/(label+"-proposals.json")):
                if proposed["status"]!="valid":
                    continue
                name=f"candidate-{label}-{proposed['slot']}"
                rows=evaluate_batch(root,name,proposed["candidate"],tasks,backend)
                useful,reason=training_useful(parent,rows)
                activation=activated(proposed["components"],rows)
                outcomes.append({"configuration":label,"slot":proposed["slot"],
                    "candidate_sha256":proposed["candidate_sha256"],"training":summarize(rows),
                    "training_losses":lost_successes(parent,rows),"training_useful":useful,
                    "reason":reason,"activated_components":activation,"feasibility_signal":useful and bool(activation)})
                write_json(root/"candidate-results.json",outcomes)
        write_json(root/"screen-summary.json",{"stage":CONFIG["stage"],"main_study":False,
            "promotions":0,"development_or_test_opened":False,"baseline":summarize(parent),
            "candidate_results":outcomes,"feasibility_by_configuration":{label:any(r["feasibility_signal"] for r in outcomes if r["configuration"]==label) for label in ("propose-small","propose-large")},
            "completed_tokens":ledger.completed_tokens,"conservative_charged_tokens":ledger.charged_tokens,
            "unfinished_calls":list(ledger.pending),"ledger_head":ledger.events[-1]["hash"]})


def run(root):
    root.mkdir(parents=True,exist_ok=False)
    tasks=make_tasks("train",CONFIG["train_tasks"],CONFIG["dataset_seed"])
    write_json(root/"freeze.json",{"stage":CONFIG["stage"],"config":CONFIG,"config_sha256":digest(CONFIG),
        "source_sha256":source_identity(),"train_sha256":dataset_hash(tasks),"created_unix":time.time(),
        "main_study":False,"phases":PHASES,"slots":[[label,slot] for label in PHASES[1:3] for slot in range(3)]})
    write_json(root/"environment.json",{"python":sys.version,"packages":{d.metadata["Name"]:d.version for d in importlib.metadata.distributions() if d.metadata.get("Name")}})
    phases=[]
    for phase in PHASES:
        start=time.monotonic()
        outcome={"phase":phase,"started_unix":time.time()}
        phases.append(outcome)
        write_json(root/"phase-status.json",phases)
        try:
            # Python subprocess.run owns and kills this exact process on timeout.
            with (root/(phase+".log")).open("x") as log:
                result=subprocess.run([sys.executable,"-m","roho.proposer_screen","--out",str(root),"--phase",phase],
                    cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,timeout=CONFIG["phase_seconds"])
            outcome.update(status="completed" if result.returncode==0 else "error",returncode=result.returncode)
        except subprocess.TimeoutExpired:
            outcome.update(status="timeout",inflight_actual_cost="unknown; retain full reservation")
        outcome["wall_seconds"]=time.monotonic()-start
        write_json(root/"phase-status.json",phases)
        print(canonical(outcome),flush=True)
        if outcome["status"]!="completed":
            raise RuntimeError("Phase aborted; retain partial artifacts. No automatic retry/resume.")
    print(canonical(read_json(root/"screen-summary.json")),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--phase",choices=PHASES)
    args=parser.parse_args()
    if args.phase:
        run_phase(args.out.resolve(),args.phase)
    else:
        run(args.out.resolve())
