import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from roho.backend import BudgetExceeded
from roho.common import digest, write_json
from roho.reserved_backend import ReservationLedger, ReservedBackend
from roho.proposer_screen import CONFIG, PHASES, run_phase, source_identity, training_useful, stability_signature, activated


class Fixture:
    kind="scripted-test-double-not-a-model"
    max_context=8192
    encode=staticmethod(lambda text:list(text.encode()))
    input_length=staticmethod(lambda messages:10)

    def generate(self,messages,maximum,seed,temperature,choices=None):
        text='{"failure_class":"unknown"}' if choices else '{"tool":"finish","args":{"answer":"0"}}'
        return text,10


def rows(successes,tokens=100):
    return [{"task_id":str(i),"success":s,"input_tokens":tokens-10,"output_tokens":10,
        "termination_reason":"finished","answer":"0","model_events":[{"text":"example"}],
        "activation_events":[]} for i,s in enumerate(successes)]


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"ledger.jsonl"

    def test_complete_shared_ceiling_and_reopen(self):
        ledger=ReservationLedger(self.path,40)
        a=ReservedBackend(Fixture(),ledger,"a")
        _,usage=a.complete([],20,1)
        self.assertEqual(usage["input_tokens"]+usage["output_tokens"],20)
        reopened=ReservationLedger(self.path,40)
        self.assertEqual(reopened.charged_tokens,20)
        with self.assertRaises(BudgetExceeded):
            ReservedBackend(Fixture(),reopened,"b").complete([],11,2)
        ReservedBackend(Fixture(),reopened,"b").complete([],10,2)
        self.assertEqual(reopened.completed_tokens,40)
        self.assertFalse(reopened.pending)

    def test_interrupted_call_conservatively_charged_and_no_resume(self):
        ledger=ReservationLedger(self.path,100)
        ledger.reserve("one",[],10,20,1,0,None)
        reopened=ReservationLedger(self.path,100)
        self.assertEqual(reopened.charged_tokens,30)
        self.assertEqual(reopened.completed_tokens,0)
        with self.assertRaises(RuntimeError):
            reopened.reserve("two",[],10,20,1,0,None)

    def test_failure_is_not_a_completed_call(self):
        inner=Fixture()
        inner.generate=lambda *args,**kwargs:(_ for _ in ()).throw(ValueError("test failure"))
        ledger=ReservationLedger(self.path,100)
        with self.assertRaises(RuntimeError):
            ReservedBackend(inner,ledger,"role").complete([],20,1)
        self.assertEqual(len(ledger.pending),1)
        self.assertEqual(ledger.completed_tokens,0)

    def test_wrong_finite_output_is_charged(self):
        ledger=ReservationLedger(self.path,100)
        with self.assertRaises(RuntimeError):
            ReservedBackend(Fixture(),ledger,"role").complete([],20,1,choices=["different"])
        self.assertEqual(ledger.completed_tokens,20)
        self.assertFalse(ledger.pending)

    def test_tampered_or_partial_ledger_rejected(self):
        ReservedBackend(Fixture(),ReservationLedger(self.path,100),"role").complete([],20,1)
        text=self.path.read_text()
        self.path.write_text(text.replace('"input_tokens":10','"input_tokens":11'))
        with self.assertRaises(ValueError):
            ReservationLedger(self.path,100)
        self.path.write_text(text+'{"unfinished":')
        with self.assertRaises(ValueError):
            ReservationLedger(self.path,100)

    def test_ceiling_cannot_change(self):
        ReservedBackend(Fixture(),ReservationLedger(self.path,100),"role").complete([],20,1)
        with self.assertRaises(ValueError):
            ReservationLedger(self.path,200)

    def test_context_error_does_not_reserve(self):
        inner=Fixture()
        inner.max_context=10
        ledger=ReservationLedger(self.path,100)
        with self.assertRaises(RuntimeError):
            ReservedBackend(inner,ledger,"role").complete([],20,1)
        self.assertFalse(self.path.exists())


class ScreenTests(unittest.TestCase):
    def test_valid_candidates_evaluated_without_promotion(self):
        class ValidFixture(Fixture):
            def generate(self,messages,maximum,seed,temperature,choices=None):
                instruction=messages[0]["content"]
                if "ROHO_CLASSIFY" in instruction:
                    return '{"failure_class":"tool_selection"}',10
                if "ROHO_PLAN" in instruction:
                    return '{"changes":{"tool_policy":"calculate_first"}}',10
                if "ROHO_EXPLAIN" in instruction:
                    return 'Scripted fixture only, not a model explanation.',10
                return super().generate(messages,maximum,seed,temperature,choices)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            tasks=[SimpleNamespace(task_id=str(i),family="fixture",template_group="fixture.only",
                files={},prompt="scripted fixture",output_path=None,
                grade=lambda answer,files,i=i:answer==str(i%2)) for i in range(10)]
            fake_transformers=SimpleNamespace(AutoTokenizer=SimpleNamespace(from_pretrained=lambda *a,**k:SimpleNamespace(encode=lambda text,**kw:list(text.encode()))))
            write_json(root/"freeze.json",{"source_sha256":source_identity(),"config_sha256":digest(CONFIG),"train_sha256":"fixture"})
            with patch("roho.proposer_screen.make_tasks",return_value=tasks), \
                 patch("roho.proposer_screen.dataset_hash",return_value="fixture"), \
                 patch("roho.proposer_screen.make_backend",side_effect=lambda root,phase,ledger:ReservedBackend(ValidFixture(),ledger,phase)), \
                 patch("roho.proposer_screen.preflight"), \
                 patch.dict("sys.modules",{"transformers":fake_transformers}):
                for phase in PHASES:
                    run_phase(root,phase)
            report=json.loads((root/"screen-summary.json").read_text())
            self.assertEqual(len(report["candidate_results"]),2)
            self.assertEqual(report["completed_tokens"],1360)
            self.assertEqual(report["promotions"],0)
            for result in report["candidate_results"]:
                self.assertEqual(result["activated_components"],["tool_policy"])
                self.assertFalse(result["training_useful"])
                self.assertEqual(result["reason"],"no_training_improvement")
            for label in ("propose-small","propose-large"):
                proposals=json.loads((root/(label+"-proposals.json")).read_text())
                self.assertEqual([r["status"] for r in proposals],["valid","duplicate_candidate","duplicate_candidate"])

    def test_training_predicate_not_a_gate(self):
        base=rows([True,False])
        self.assertEqual(training_useful(base,rows([False,False]))[1],"training_regression")
        self.assertEqual(training_useful(base,rows([True,True],111))[1],"training_cost_cap")
        self.assertFalse(training_useful(base,rows([True,False],96))[0])
        self.assertTrue(training_useful(base,rows([True,False],95))[0])
        self.assertTrue(training_useful(base,rows([True,True],110))[0])
        with self.assertRaises(ValueError):
            training_useful(base,rows([True]))

    def test_stability_includes_generated_text_and_cost(self):
        first=rows([True,False])
        other=rows([True,False])
        other[0]["wall_seconds"]=123
        self.assertEqual(stability_signature(first),stability_signature(other))
        other[0]["model_events"][0]["text"]="changed"
        self.assertNotEqual(stability_signature(first),stability_signature(other))
        self.assertNotEqual(stability_signature(first),stability_signature(rows([True,False],99)))

    def test_activation_does_not_infer_unused_recovery(self):
        records=rows([True])
        records[0]["activation_events"]=[{"event":"initial_prompt"},{"event":"tool_order","differs_from_standard":False}]
        self.assertEqual(activated(["system_prompt","tool_policy","recovery_policy"],records),["system_prompt"])

    def test_end_to_end_phases_with_labeled_fixture(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            tasks=[SimpleNamespace(task_id=str(i),family="fixture",template_group="fixture.only",
                files={},prompt="scripted fixture",output_path=None,
                grade=lambda answer,files,i=i:answer==str(i%2)) for i in range(10)]
            def backend(root,phase,ledger):
                return ReservedBackend(Fixture(),ledger,phase)
            fake_transformers=SimpleNamespace(AutoTokenizer=SimpleNamespace(from_pretrained=lambda *a,**k:SimpleNamespace(encode=lambda text,**kw:list(text.encode()))))
            write_json(root/"freeze.json",{"source_sha256":source_identity(),"config_sha256":digest(CONFIG),"train_sha256":"fixture"})
            with patch("roho.proposer_screen.make_tasks",return_value=tasks) as make, \
                 patch("roho.proposer_screen.dataset_hash",return_value="fixture"), \
                 patch("roho.proposer_screen.make_backend",side_effect=backend), \
                 patch("roho.proposer_screen.preflight"), \
                 patch.dict("sys.modules",{"transformers":fake_transformers}):
                for phase in PHASES:
                    run_phase(root,phase)
                self.assertTrue(all(call.args[0]=="train" for call in make.call_args_list))
            report=json.loads((root/"screen-summary.json").read_text())
            self.assertEqual(report["promotions"],0)
            self.assertFalse(report["development_or_test_opened"])
            self.assertEqual(report["candidate_results"],[])
            self.assertEqual(report["completed_tokens"],720)
            self.assertFalse(any(report["feasibility_by_configuration"].values()))


if __name__=="__main__":
    unittest.main()
