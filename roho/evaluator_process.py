"""Development evaluator with a narrow JSON IPC interface and private traces.

This rehearsal component is NOT a main-study runner or an OS security boundary
against the same-user host. It keeps private labels/development traces out of
optimizer-facing messages by construction. There is no final-test/dump endpoint.
Process termination bounds a stuck RPC, but interrupted GPU work is not fully
metered and must never be reported as exact completed cost.
"""
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import re
import time

from benchmark.adapter import BoundTask
from benchmark.contracts import Task, Solution, grade
from .agent import episode
from .backend import HFBackend, MockBackend
from .harness import H0, eligible, operator_contract, summarize
from .provenance import canonical, digest, require, strict_loads

BUNDLE_VERSION="roho-private-development-v1"


def evaluator_source_hash():
    root=Path(__file__).resolve().parents[1]
    paths=("roho/evaluator_process.py","roho/agent.py","roho/backend.py","roho/common.py",
           "roho/harness.py","roho/tools.py","roho/provenance.py","roho/decoding.py",
           "benchmark/contracts.py","benchmark/adapter.py")
    return digest({p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths})


def _write_private(path, value):
    # Never overwrite an earlier trace or receipt. A response is sent only after
    # its private audit record has been flushed to the filesystem.
    raw=(canonical(value)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return hashlib.sha256(raw).hexdigest()


def _load_bundle(path, expected_sha):
    raw=Path(path).read_bytes()
    require(len(raw)<=16_000_000,"Private bundle too large")
    require(hashlib.sha256(raw).hexdigest()==expected_sha,"Private bundle hash mismatch")
    bundle=strict_loads(raw)
    require(set(bundle)=={"version","scope","train","dev"} and bundle["version"]==BUNDLE_VERSION,
            "Invalid private bundle")
    require(bundle["scope"] in ("software_fixture","development_rehearsal"),"Main data not supported")
    bound,seen={},set()
    for split in ("train","dev"):
        records=bundle[split]
        require(isinstance(records,list) and 0<len(records)<=120,"Invalid private split")
        bound[split]=[]
        for record in records:
            require(isinstance(record,dict) and set(record)=={"task","solution"},"Invalid private record")
            payload=record["task"]
            require(isinstance(payload,dict) and set(payload)=={"task_id","family","group_id","instruction","inputs","outputs","namespace"},
                    "Invalid private task")
            require(payload["namespace"]==split,"Task placed in wrong private split")
            task=Task(**{**payload,"inputs":tuple(tuple(x) for x in payload["inputs"]),"outputs":tuple(payload["outputs"])})
            require(task.task_id not in seen,"Duplicate private task identity")
            seen.add(task.task_id)
            private=record["solution"]
            require(isinstance(private,dict) and set(private)=={"answer","artifacts"},"Invalid solution fields")
            solution=Solution(private["answer"],tuple(tuple(x) for x in private["artifacts"]))
            # Validate oracle shape/types in the owner process without returning it.
            grade(task,solution,"",task.files,False)
            bound[split].append(BoundTask(task,solution))
    return bundle["scope"],bound


class _FaultFixtureBackend(MockBackend):
    def __init__(self, root, mode, **kwargs):
        super().__init__(root,**kwargs)
        self.mode=mode

    def generate(self,*args,**kwargs):
        if self.mode=="fixture-delay":
            time.sleep(.5)
        if self.mode=="fixture-error":
            raise RuntimeError("PRIVATE_ERROR_CANARY must never appear in an optimizer reply")
        return super().generate(*args,**kwargs)


def _backend(root, kind, config, scope):
    if kind in ("fixture-zero","fixture-delay","fixture-error"):
        require(scope=="software_fixture","Fixture backends cannot run research rehearsals")
        return _FaultFixtureBackend(root,kind,budget=config["token_ceiling"])
    require(kind=="hf","Unknown evaluator backend")
    require(scope=="development_rehearsal","HF requires an explicit development rehearsal")
    require(re.fullmatch(r"[0-9a-f]{40}",config.get("revision","")) is not None,"HF revision must be pinned")
    return HFBackend(root,config["model_id"],config["revision"],config["max_context"],budget=config["token_ceiling"])


def _validate_config(config):
    required={"max_steps","task_seconds","history_pairs","max_new_tokens","max_context","attempt_seeds","max_batches","token_ceiling"}
    require(isinstance(config,dict) and required<=set(config)<=required|{"model_id","revision"},"Invalid evaluator configuration")
    for key in required-{"attempt_seeds"}:
        require(type(config[key]) is int and config[key]>0,"Invalid evaluator bound: "+key)
    require(config["history_pairs"]>=2 and config["max_batches"]<=100,"Evaluator bounds exceeded")
    seeds=config["attempt_seeds"]
    require(isinstance(seeds,list) and seeds and all(type(s) is int and s>=0 for s in seeds)
            and seeds==sorted(set(seeds)) and len(seeds)<=5,"Invalid attempt seeds")


def _validate_harness(harness, backend):
    require(isinstance(harness,dict) and set(harness)==set(H0),"Unexpected harness fields")
    require(isinstance(harness["system_prompt"],str) and 0<len(harness["system_prompt"])<=12000,"Invalid prompt")
    options,_=operator_contract("effective-v2")
    for key,allowed in options.items():
        require(type(harness[key]) is type(allowed[0]) and harness[key] in allowed,"Invalid policy")
    require(len(backend.encode(canonical(harness)))<=4096,"Harness size exceeded")


def _paired(rows):
    # The legacy gate checks task_id. Bind it to the full task/attempt unit here
    # so repeated attempts cannot overwrite one another inside lost_successes.
    return [{**row,"task_id":digest([row["task_id"],row["attempt_seed"]])} for row in rows]


def _worker(connection,bundle_path,bundle_sha,private_root,config,kind):
    root=Path(private_root)
    request_id=None
    try:
        _validate_config(config)
        scope,tasks=_load_bundle(bundle_path,bundle_sha)
        root.mkdir(mode=0o700,parents=False,exist_ok=False)
        backend=_backend(root,kind,config,scope)
        source_sha=evaluator_source_hash()
        run_binding=digest({"bundle":bundle_sha,"config":config,"backend_kind":kind,"source":source_sha})
        batches={}
        baseline=None
        gate_count=0
        connection.send_bytes(canonical({"ok":True,"event":"ready","worker_pid":os.getpid(),"scope":scope,
                                         "bundle_sha256":bundle_sha,"backend":backend.kind,
                                         "runtime_source_sha256":source_sha}).encode())

        def evaluate(harness, role):
            _validate_harness(harness,backend)
            require(len(batches)<config["max_batches"],"Evaluation batch ceiling reached")
            harness_sha=digest(harness)
            handle=digest({"run_binding":run_binding,"harness":harness_sha,"ordinal":len(batches)})
            rows={"train":[],"dev":[]}
            # A single global evaluator budget includes all completed task calls.
            # Proposer costs are elsewhere: this is not yet the full search budget.
            backend.scope="private-evaluation"
            for split in ("train","dev"):
                for task in tasks[split]:
                    for attempt in config["attempt_seeds"]:
                        generation_seed=int(digest([task.task_id,attempt])[:8],16)
                        row=episode(task,harness,backend,config,generation_seed)
                        row.update(split=split,attempt_seed=attempt,generation_seed=generation_seed,harness_sha256=harness_sha)
                        rows[split].append(row)
            audit={"scope":scope,"role":role,"bundle_sha256":bundle_sha,"harness":harness,"rows":rows,
                   "runtime_source_sha256":source_sha,"run_binding":run_binding,
                   "backend":backend.kind,"config":config}
            artifact_sha=_write_private(root/(handle+".json"),audit)
            batches[handle]={"harness_sha256":harness_sha,"rows":rows,"audit_sha256":artifact_sha}
            by_id={t.task_id:t for t in tasks["train"]}
            failures=[r for r in rows["train"] if not r["success"]][:3]
            evidence=[{"task_id":r["task_id"],"attempt_seed":r["attempt_seed"],
                       "prompt":by_id[r["task_id"]].prompt,"termination_reason":r["termination_reason"],
                       "events":canonical(r["events"][-4:])[:1800]} for r in failures]
            return {"evaluation_id":handle,"harness_sha256":harness_sha,"private_audit_sha256":artifact_sha,
                    "train":summarize(rows["train"]),"training_failures":evidence,
                    "development_task_attempts":len(rows["dev"]),
                    "completed_task_tokens":sum(r["input_tokens"]+r["output_tokens"] for split in rows for r in rows[split]),
                    "cost_scope":"Completed evaluator calls only; excludes proposer and interrupted in-flight work."}

        while True:
            request=strict_loads(connection.recv_bytes(1_000_000))
            require(isinstance(request,dict) and "request_id" in request and "command" in request,"Malformed request")
            request_id=request["request_id"]
            command=request["command"]
            allowed={"close":{"request_id","command"},"baseline":{"request_id","command"},
                     "evaluate":{"request_id","command","harness"},
                     "judge":{"request_id","command","parent","candidate","gate"}}
            if command not in allowed or set(request)!=allowed[command]:
                connection.send_bytes(canonical({"ok":False,"request_id":request_id,"error":"unsupported_request"}).encode())
                continue
            if command=="close":
                connection.send_bytes(canonical({"ok":True,"request_id":request_id,"result":{"closed":True}}).encode())
                break
            if command=="baseline":
                require(baseline is None,"Baseline already evaluated; no implicit re-selection")
                result=evaluate(H0,"baseline")
                baseline=result["evaluation_id"]
            elif command=="evaluate":
                require(baseline is not None,"Baseline must be recorded first")
                result=evaluate(request["harness"],"candidate-or-stability-rehearsal")
            else:
                require(baseline is not None and request["parent"] in batches and request["candidate"] in batches,"Unknown evaluation handle")
                require(request["gate"] in ("aggregate","task"),"Invalid gate")
                parent,child,base=(batches[handle] for handle in (request["parent"],request["candidate"],baseline))
                p,c,b=parent["rows"],child["rows"],base["rows"]
                ok,reason=eligible(_paired(p["train"]),_paired(p["dev"]),_paired(c["train"]),_paired(c["dev"]),
                                   _paired(b["train"])+_paired(b["dev"]),request["gate"])
                audit={"parent":request["parent"],"candidate":request["candidate"],"baseline":baseline,
                       "gate":request["gate"],"eligible":ok,"reason":reason,
                       "parent_dev":summarize(p["dev"]),"candidate_dev":summarize(c["dev"])}
                audit_sha=_write_private(root/f"gate-{gate_count:06}.json",audit)
                gate_count+=1
                result={"eligible":ok,"reason":reason,"private_audit_sha256":audit_sha}
            connection.send_bytes(canonical({"ok":True,"request_id":request_id,"result":result}).encode())
    except EOFError:
        pass
    except BaseException as exc:
        # Never forward raw exception strings: they may contain private task text.
        if root.is_dir():
            try:
                _write_private(root/f"failure-{time.monotonic_ns()}.json",{"error_type":type(exc).__name__,
                    "message_sha256":hashlib.sha256(str(exc).encode()).hexdigest(),"request_id":request_id,
                    "status":"aborted; incomplete work is not a valid evaluation"})
            except OSError:
                pass
        try:
            connection.send_bytes(canonical({"ok":False,"request_id":request_id,"error":"private_evaluation_failed"}).encode())
        except (BrokenPipeError,EOFError,OSError):
            pass
    finally:
        connection.close()


class EvaluatorError(RuntimeError):
    pass


class EvaluationDeadlineExceeded(EvaluatorError):
    pass


class EvaluatorProcess:
    def __init__(self,bundle_path,bundle_sha256,private_root,config,backend_kind="fixture-zero",
                 deadline_seconds=60,startup_seconds=60):
        require(type(deadline_seconds) in (int,float) and 0<deadline_seconds<=3600,"Invalid RPC deadline")
        require(type(startup_seconds) in (int,float) and 0<startup_seconds<=3600,"Invalid startup deadline")
        self.root=Path(private_root)
        require(not self.root.exists() and self.root.parent.is_dir(),"Use a new private output directory")
        self.deadline=deadline_seconds
        self.request_id=0
        self.closed=False
        context=multiprocessing.get_context("spawn")
        self.connection,child=context.Pipe(duplex=True)
        self.process=context.Process(target=_worker,args=(child,str(bundle_path),bundle_sha256,str(self.root),config,backend_kind),daemon=True)
        self.process.start()
        child.close()
        try:
            self.ready=self._receive(startup_seconds)
        except BaseException:
            self._terminate()
            raise

    def _terminate(self):
        if self.process.is_alive():
            self.process.terminate()
            self.process.join(timeout=2)
            if self.process.is_alive():
                self.process.kill()
                self.process.join(timeout=2)
        else:
            self.process.join(timeout=1)
        self.connection.close()
        self.closed=True

    def _receive(self,seconds):
        if not self.connection.poll(seconds):
            self._terminate()
            if self.root.is_dir():
                _write_private(self.root/f"interruption-{time.monotonic_ns()}.json",{
                    "status":"deadline_exceeded; no automatic restart",
                    "inflight_cost":"unknown; completed-call ledger is a lower bound",
                    "request_id":self.request_id})
            raise EvaluationDeadlineExceeded("Evaluator deadline exceeded; process stopped, in-flight accounting incomplete")
        try:
            response=strict_loads(self.connection.recv_bytes(1_000_000))
        except (EOFError,OSError) as exc:
            self._terminate()
            raise EvaluatorError("Evaluator exited without a completed response") from exc
        if not response.get("ok"):
            error=response.get("error","invalid_response")
            if error!="unsupported_request":
                self._terminate()
            raise EvaluatorError(error)
        return response

    def request(self,command,**fields):
        if self.closed:
            raise EvaluatorError("Evaluator is closed; restart is not automatic")
        self.request_id+=1
        payload={"request_id":self.request_id,"command":command,**fields}
        self.connection.send_bytes(canonical(payload).encode())
        response=self._receive(self.deadline)
        if response.get("request_id")!=self.request_id:
            self._terminate()
            raise EvaluatorError("Evaluator response mismatch")
        return response["result"]

    def close(self):
        if not self.closed:
            try:
                self.request("close")
            finally:
                self._terminate()

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.close()
