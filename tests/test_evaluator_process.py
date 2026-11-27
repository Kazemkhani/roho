"""Real spawned processes, scripted backend only. No GPU/model research result."""
from dataclasses import asdict, replace
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from benchmark.contracts import canonical
from benchmark.generate import instantiate
from benchmark.reference import solve
from roho.evaluator_process import (BUNDLE_VERSION, EvaluatorError, EvaluatorProcess,
                                   EvaluationDeadlineExceeded, _paired, evaluator_source_hash)
from roho.harness import H0, eligible

CONFIG={"max_steps":4,"task_seconds":10,"history_pairs":2,"max_new_tokens":128,"max_context":8192,
        "attempt_seeds":[17,18],"max_batches":4,"token_ceiling":100000}


def bundle(directory):
    data={"version":BUNDLE_VERSION,"scope":"software_fixture","train":[],"dev":[]}
    for split in ("train","dev"):
        zero=instantiate("calculation.clock_elapsed",19,namespace=split)
        zero=replace(zero,inputs=(("data.json",canonical({"start":"10:00","end":"10:00"})),))
        other=instantiate("retrieval.alias_chain",19,namespace=split)
        if split=="dev":
            other=replace(other,instruction=other.instruction+" PRIVATE_DEV_CASE_CANARY",
                          inputs=tuple(sorted({**other.files,"values.json":canonical({"end":"PRIVATE_ORACLE_CANARY"})}.items())))
        else:
            other=replace(other,instruction=other.instruction+" PUBLIC_TRAIN_CANARY")
        for task in (zero,other):
            data[split].append({"task":asdict(task),"solution":asdict(solve(task))})
    path=directory/"owner-bundle.json"
    raw=canonical(data).encode()
    path.write_bytes(raw)
    return path,hashlib.sha256(raw).hexdigest()


class EvaluatorProcessTests(unittest.TestCase):
    def test_child_owns_private_traces_and_returns_training_only(self):
        with tempfile.TemporaryDirectory(prefix="roho-evaluator-test-") as temp:
            directory=Path(temp)
            path,sha=bundle(directory)
            root=directory/"private"
            with EvaluatorProcess(path,sha,root,CONFIG,startup_seconds=10) as evaluator:
                self.assertNotEqual(evaluator.ready["worker_pid"],os.getpid())
                self.assertEqual(evaluator.ready["runtime_source_sha256"],evaluator_source_hash())
                baseline=evaluator.request("baseline")
                candidate=evaluator.request("evaluate",harness={**H0,"system_prompt":"Check the supplied input before answering."})
                decision=evaluator.request("judge",parent=baseline["evaluation_id"],candidate=candidate["evaluation_id"],gate="task")
                public=json.dumps([evaluator.ready,baseline,candidate,decision])
                self.assertNotIn("PRIVATE_DEV_CASE_CANARY",public)
                self.assertNotIn("PRIVATE_ORACLE_CANARY",public)
                self.assertIn("PUBLIC_TRAIN_CANARY",public)
                self.assertEqual(baseline["train"]["n"],4)
                self.assertEqual(baseline["development_task_attempts"],4)
                self.assertEqual(set(decision),{"eligible","reason","private_audit_sha256"})
                self.assertFalse(decision["eligible"])
                raw=(root/(baseline["evaluation_id"]+".json")).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(),baseline["private_audit_sha256"])
                self.assertIn("PRIVATE_DEV_CASE_CANARY",raw.decode())
                private=json.loads(raw)
                self.assertEqual(len(private["rows"]["dev"]),4)
                self.assertEqual(root.stat().st_mode & 0o777,0o700)
            self.assertFalse(evaluator.process.is_alive())

    def test_no_dump_test_or_custom_field_endpoint(self):
        with tempfile.TemporaryDirectory(prefix="roho-evaluator-test-") as temp:
            directory=Path(temp)
            path,sha=bundle(directory)
            with EvaluatorProcess(path,sha,directory/"private",CONFIG,startup_seconds=10) as evaluator:
                for command,kwargs in (("dump",{}),("test",{}),("baseline",{"include_private":True})):
                    with self.subTest(command=command),self.assertRaisesRegex(EvaluatorError,"unsupported_request"):
                        evaluator.request(command,**kwargs)
                self.assertTrue(evaluator.process.is_alive())
                evaluator.request("baseline")

    def test_repeated_baseline_is_not_silently_reselected(self):
        with tempfile.TemporaryDirectory(prefix="roho-evaluator-test-") as temp:
            directory=Path(temp)
            path,sha=bundle(directory)
            evaluator=EvaluatorProcess(path,sha,directory/"private",CONFIG,startup_seconds=10)
            evaluator.request("baseline")
            with self.assertRaisesRegex(EvaluatorError,"private_evaluation_failed"):
                evaluator.request("baseline")
            self.assertTrue(evaluator.closed)
            self.assertFalse(evaluator.process.is_alive())

    def test_fault_does_not_forward_private_exception_or_become_success(self):
        with tempfile.TemporaryDirectory(prefix="roho-evaluator-test-") as temp:
            directory=Path(temp)
            path,sha=bundle(directory)
            evaluator=EvaluatorProcess(path,sha,directory/"private",CONFIG,backend_kind="fixture-error",startup_seconds=10)
            with self.assertRaises(EvaluatorError) as error:
                evaluator.request("baseline")
            self.assertEqual(str(error.exception),"private_evaluation_failed")
            self.assertNotIn("PRIVATE_ERROR_CANARY",str(error.exception))
            self.assertFalse(evaluator.process.is_alive())
            failures=list((directory/"private").glob("failure-*.json"))
            self.assertEqual(len(failures),1)
            self.assertNotIn("PRIVATE_ERROR_CANARY",failures[0].read_text())

    def test_deadline_stops_exact_worker_without_automatic_restart(self):
        with tempfile.TemporaryDirectory(prefix="roho-evaluator-test-") as temp:
            directory=Path(temp)
            path,sha=bundle(directory)
            evaluator=EvaluatorProcess(path,sha,directory/"private",CONFIG,backend_kind="fixture-delay",deadline_seconds=.05,startup_seconds=10)
            with self.assertRaises(EvaluationDeadlineExceeded):
                evaluator.request("baseline")
            self.assertFalse(evaluator.process.is_alive())
            with self.assertRaisesRegex(EvaluatorError,"closed"):
                evaluator.request("baseline")
            interruptions=list((directory/"private").glob("interruption-*.json"))
            self.assertEqual(len(interruptions),1)
            self.assertIn("lower bound",json.loads(interruptions[0].read_text())["inflight_cost"])

    def test_hash_mismatch_aborts_before_output_creation(self):
        with tempfile.TemporaryDirectory(prefix="roho-evaluator-test-") as temp:
            directory=Path(temp)
            path,_=bundle(directory)
            with self.assertRaises(EvaluatorError):
                EvaluatorProcess(path,"0"*64,directory/"private",CONFIG,startup_seconds=10)
            self.assertFalse((directory/"private").exists())

    def test_existing_directory_never_overwritten(self):
        with tempfile.TemporaryDirectory(prefix="roho-evaluator-test-") as temp:
            directory=Path(temp)
            path,sha=bundle(directory)
            with self.assertRaises(ValueError):
                EvaluatorProcess(path,sha,directory,CONFIG,startup_seconds=10)
            self.assertTrue(path.exists())

    def test_main_scope_is_refused(self):
        with tempfile.TemporaryDirectory(prefix="roho-evaluator-test-") as temp:
            directory=Path(temp)
            path,_=bundle(directory)
            data=json.loads(path.read_text())
            data["scope"]="main"
            raw=canonical(data).encode()
            path.write_bytes(raw)
            with self.assertRaises(EvaluatorError):
                EvaluatorProcess(path,hashlib.sha256(raw).hexdigest(),directory/"private",CONFIG,startup_seconds=10)

    def test_repeat_pairing_keeps_losses_on_the_correct_attempt(self):
        def rows(outcomes):
            return [{"task_id":"one-task","attempt_seed":seed,"success":success,"input_tokens":10,"output_tokens":0} for seed,success in enumerate(outcomes)]
        parent_train,child_train=_paired(rows([False,False])),_paired(rows([True,False]))
        parent_dev,child_dev=_paired(rows([True,False])),_paired(rows([False,True]))
        self.assertTrue(eligible(parent_train,parent_dev,child_train,child_dev,parent_train+parent_dev,"aggregate")[0])
        self.assertFalse(eligible(parent_train,parent_dev,child_train,child_dev,parent_train+parent_dev,"task")[0])


if __name__=="__main__":
    unittest.main()
