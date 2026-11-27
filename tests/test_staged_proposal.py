"""Software checks only; no synthetic output is empirical LLM evidence."""
import contextlib
import copy
import io
import json
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from roho.backend import BudgetExceeded, MockBackend
from roho.common import canonical, digest, read_json, write_json
from roho.experiment import run, validate_config
from roho.harness import H0, ARMS, apply_candidate, operator_contract
from roho.proposal import ABSTAIN, plan_choices, staged_proposal


class Scripted(MockBackend):
    def __init__(self, root, replies, **kwargs):
        super().__init__(root, **kwargs)
        self.replies = iter(replies)
        self.requests = []

    def generate(self, messages, max_new_tokens, seed, temperature, choices=None):
        self.requests.append(copy.deepcopy(messages))
        text = next(self.replies)
        if choices is not None:
            assert text in choices
        return text, len(text.encode())


def propose(backend, cache=None, allowed=None, budget=3, checkpoint=lambda: None):
    return staged_proposal(H0, [{"task_id": "train-fixture", "events": "wrong keys"}],
        allowed or ["system_prompt", "recovery_policy"], budget, 0, "tool_argument",
        backend, 7, {} if cache is None else cache, checkpoint)


class StagedProposalTests(unittest.TestCase):
    def test_independent_stage_auditor_reconstructs_and_rejects_altered_text(self):
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location("staged_independent_audit", root / "scripts/audit_contract_smoke.py")
        auditor = importlib.util.module_from_spec(spec); spec.loader.exec_module(auditor)
        events = [{"error": "wrong argument keys"}]
        rows = [{"task_id": "train-0000", "success": False, "termination_reason": "tool_error",
                 "events": events, "model_events": [{"messages": [{"role": "system", "content": "fixture"},
                     {"role": "user", "content": "Fixture task\nAvailable virtual files: []"}]}]}]
        evidence = [{"task_id": "train-0000", "prompt": "Fixture task", "termination_reason": "tool_error",
                     "events": canonical(events)}]
        with tempfile.TemporaryDirectory() as tmp:
            backend = Scripted(tmp, [canonical({"changes": {"system_prompt": None}}), "Instruction fixture", "Rationale fixture"])
            backend.scope = "D"
            cache = {}
            saved = staged_proposal(H0, evidence, ["system_prompt", "recovery_policy"], 3, 0,
                "tool_argument", backend, 7, cache, lambda: None)
            state = {"config": {"seed": 7}, "diagnoses": {"D:0:0": {"failure_class": "tool_argument"}},
                     "proposals": {"D:0:0": saved}, "proposal_stages": {"D:0:0": cache}}
            usage, counts = auditor.audit_stages(state, rows)
            self.assertEqual(len(usage), 3)
            self.assertEqual(counts, {"plan": 1, "prompt": 1, "hypothesis": 1})
            state["proposals"]["D:0:0"]["text"] = canonical({"changes": {"system_prompt": "Hand replacement"}, "hypothesis": "fixture"})
            with self.assertRaisesRegex(ValueError, "altered"):
                auditor.audit_stages(state, rows)

    def test_all_finite_plans_respect_mask_budget_types_and_effective_options(self):
        _, masks = operator_contract("effective-v2")
        for arm in "BCDE":
            for diagnosis, mask in masks.items():
                allowed = mask if ARMS[arm]["directed"] else list(H0)
                choices = plan_choices(H0, allowed, ARMS[arm]["budget"])
                self.assertEqual(len(choices), len(set(choices)))
                self.assertIn(ABSTAIN, choices)
                for text in choices:
                    if text == ABSTAIN:
                        continue
                    changes = json.loads(text)["changes"]
                    if "system_prompt" in changes:
                        self.assertIsNone(changes["system_prompt"])
                        changes["system_prompt"] = "Fixture instruction, not model evidence."
                    self.assertNotIn("read_first", changes.values())
                    child, components = apply_candidate(H0, {"changes": changes, "hypothesis": "fixture"},
                        arm, diagnosis, lambda s: list(s.encode()), "effective-v2")
                    self.assertTrue(components)
                    self.assertLessEqual(len(components), ARMS[arm]["budget"])
                    if ARMS[arm]["directed"]:
                        self.assertTrue(set(components) <= set(mask))

    def test_noop_enum_choices_excluded_for_nonbaseline_parent(self):
        parent = {**H0, "recovery_policy": 2}
        texts = plan_choices(parent, ["recovery_policy"], 1)
        values = [json.loads(t)["changes"]["recovery_policy"] for t in texts if t != ABSTAIN]
        self.assertEqual(sorted(values), [0, 1])
        with self.assertRaises(ValueError):
            plan_choices({**H0, "tool_policy": "read_first"}, list(H0), 3)

    def test_abstention_consumes_one_call_and_no_draft(self):
        with tempfile.TemporaryDirectory() as tmp:
            backend = Scripted(tmp, [ABSTAIN])
            result = propose(backend)
            self.assertEqual(result["status"], "abstained")
            self.assertEqual(result["stage_names"], ["plan"])
            self.assertEqual(len(backend.requests), 1)
            self.assertEqual(result["usage"]["output_tokens"], len(ABSTAIN))

    def test_prompt_is_verbatim_and_rationale_is_model_text(self):
        plan = canonical({"changes": {"system_prompt": None, "recovery_policy": 1}})
        prompt = '  Raw instruction\n__import__("os").system("false")\n'
        rationale = "Test hypothesis: no efficacy inference."
        with tempfile.TemporaryDirectory() as tmp:
            backend = Scripted(tmp, [plan, prompt, rationale])
            result = propose(backend)
            proposal = json.loads(result["text"])
            self.assertEqual(proposal["changes"]["system_prompt"], prompt)
            self.assertEqual(proposal["hypothesis"], rationale)
            self.assertEqual(result["stage_names"], ["plan", "prompt", "hypothesis"])
            calls = [json.loads(x) for x in backend.path.read_text().splitlines()]
            for field in ("input_tokens", "output_tokens", "seconds"):
                self.assertEqual(result["usage"][field], sum(c[field] for c in calls))

    def test_enum_only_plan_has_no_prompt_call(self):
        plan = canonical({"changes": {"recovery_policy": 1}})
        with tempfile.TemporaryDirectory() as tmp:
            backend = Scripted(tmp, [plan, "Recovery fixture hypothesis"])
            result = propose(backend)
            self.assertEqual(result["stage_names"], ["plan", "hypothesis"])
            self.assertNotIn("system_prompt", json.loads(result["text"])["changes"])

    def test_completed_stages_resume_without_resampling(self):
        plan = canonical({"changes": {"system_prompt": None}})
        cache, checkpoints = {}, []
        with tempfile.TemporaryDirectory() as tmp:
            backend = Scripted(tmp, [plan, "Instruction fixture", "Rationale fixture"])
            first = propose(backend, cache, checkpoint=lambda: checkpoints.append(copy.deepcopy(cache)))
            count = len(backend.path.read_text().splitlines())
            second = propose(backend, cache)
            self.assertEqual(first, second)
            self.assertEqual(count, len(backend.path.read_text().splitlines()))
            self.assertEqual(len(checkpoints), 4)  # context plus three completed calls
            changed = copy.deepcopy(cache)
            changed["context_hash"] = digest("different parent")
            with self.assertRaisesRegex(ValueError, "context changed"):
                propose(backend, changed)

    def test_interrupted_stage_preserved_and_charged(self):
        class StopAfterPlan(Scripted):
            def complete(self, *args, **kwargs):
                if self.requests:
                    raise BudgetExceeded("fixture ceiling")
                return super().complete(*args, **kwargs)
        plan = canonical({"changes": {"system_prompt": None}})
        cache = {}
        with tempfile.TemporaryDirectory() as tmp:
            backend = StopAfterPlan(tmp, [plan])
            with self.assertRaises(BudgetExceeded):
                propose(backend, cache)
            self.assertEqual(set(cache["calls"]), {"plan"})
            self.assertGreater(backend.usage["baseline"], 0)
            resumed = Scripted(tmp, ["Instruction fixture", "Rationale fixture"])
            result = propose(resumed, cache)
            self.assertEqual(len(resumed.requests), 2)
            self.assertEqual(len(resumed.path.read_text().splitlines()), 3)
            self.assertEqual(result["usage"]["input_tokens"] + result["usage"]["output_tokens"],
                             resumed.usage["baseline"])

    def test_evidence_never_enters_system_instructions(self):
        with tempfile.TemporaryDirectory() as tmp:
            backend = Scripted(tmp, [canonical({"changes": {"system_prompt": None}}), "fixture", "fixture"])
            propose(backend)
            for messages in backend.requests:
                self.assertNotIn("train-fixture", messages[0]["content"])
                self.assertIn("train-fixture", messages[1]["content"])

    def test_versioned_masks_and_alias_rejection(self):
        old_options, old_masks = operator_contract()
        options, masks = operator_contract("effective-v2")
        self.assertIn("read_first", old_options["tool_policy"])
        self.assertNotIn("read_first", options["tool_policy"])
        self.assertNotIn("system_prompt", old_masks["tool_argument"])
        self.assertIn("system_prompt", masks["tool_argument"])
        with self.assertRaisesRegex(ValueError, "Invalid tool_policy"):
            apply_candidate(H0, {"changes": {"tool_policy": "read_first"}, "hypothesis": "fixture"},
                            "B", "unknown", lambda s: list(s), "effective-v2")

    def test_empty_generated_fields_fail_without_repair(self):
        for changes, hypothesis in (({"system_prompt": "  "}, "hypothesis"),
                                    ({"recovery_policy": 1}, " ")):
            with self.assertRaisesRegex(ValueError, "Empty generated"):
                apply_candidate(H0, {"changes": changes, "hypothesis": hypothesis},
                                "D", "tool_argument", lambda s: list(s), "effective-v2")

    def test_new_profile_pairing_and_end_to_end_mock_abstention(self):
        root = Path(__file__).resolve().parents[1]
        config = read_json(root / "configs/kaggle-enum-smoke.json")
        config.update(operator_profile="effective-v2", proposer="staged-plan-v1", arms=["A", "C"])
        validate_config(config)
        for key in ("operator_profile", "proposer"):
            bad = dict(config); bad.pop(key)
            with self.assertRaises(ValueError):
                validate_config(bad)
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            cfg, out = Path(tmp) / "config.json", Path(tmp) / "run"
            write_json(cfg, config)
            with patch("roho.experiment.backend_for", side_effect=lambda path, *_: MockBackend(path)):
                run(cfg, out, "mock")
            state = read_json(out / "state.json")
            self.assertTrue(state["frozen"])
            self.assertEqual(state["arms"]["C"]["harness"], H0)
            self.assertEqual(len(state["proposal_stages"]), 3)
            self.assertTrue(all(d["reason"] == "invalid_proposal: proposal_abstained" for d in state["decisions"]))


if __name__ == "__main__":
    unittest.main()
