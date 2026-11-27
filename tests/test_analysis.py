"""Synthetic arithmetic/pairing tests, not empirical ROHO results."""
import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("paired", Path(__file__).resolve().parents[1] / "scripts/analyze_paired.py")
analysis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analysis)


def fixture():
    rows = []
    for group in range(4):
        for arm in "ACD":
            rows.append({"arm": arm, "search_seed": 1, "attempt_seed": 8,
                         "task_id": f"t{group}", "template_group": f"g{group}", "family": "example",
                         "split": "test", "success": arm != "C", "input_tokens": 10, "output_tokens": 2})
    return rows


class PairedAnalysisTests(unittest.TestCase):
    def test_known_contrast_and_pairing(self):
        result = analysis.analyze(fixture(), 100)["seed_specific"]["1"]
        self.assertEqual(result["point"]["regression_difference_D_minus_C"], -1)
        self.assertEqual(result["point"]["success_difference_D_minus_C"], 1)
        self.assertEqual(result["point"]["mean_token_ratio_D_over_C"], 1)
        self.assertTrue(result["joint_criteria_satisfied_conditionally"])

    def test_order_invariant(self):
        rows = fixture()
        self.assertEqual(analysis.analyze(rows, 100), analysis.analyze(list(reversed(rows)), 100))

    def test_task_attempt_seeds_can_differ_across_optimizer_seeds(self):
        rows = fixture()
        second = copy.deepcopy(rows)
        for row in second:
            row.update(search_seed=2, attempt_seed=9)
        result = analysis.analyze(rows + second, 100)
        self.assertEqual(result["search_seeds"], [1, 2])
        self.assertEqual(result["seed_specific"]["1"]["point"], result["seed_specific"]["2"]["point"])
        second = [row for row in second if row["task_id"] != "t0"]
        with self.assertRaisesRegex(ValueError, "coverage"):
            analysis.analyze(rows + second, 100)

    def test_zero_denominators_not_zero_risk(self):
        rows = fixture()
        for row in rows:
            row.update(success=False, input_tokens=0, output_tokens=0)
        result = analysis.analyze(rows, 100)["seed_specific"]["1"]
        self.assertIsNone(result["point"]["regression_difference_D_minus_C"])
        self.assertIsNone(result["percentile_95_intervals"]["mean_token_ratio_D_over_C"])
        self.assertFalse(result["joint_criteria_satisfied_conditionally"])

    def test_unchanged_harness_does_not_support_superiority(self):
        rows = fixture()
        for row in rows:
            row["success"] = True
        result = analysis.analyze(rows, 100)["seed_specific"]["1"]
        self.assertFalse(result["joint_criteria_satisfied_conditionally"])

    def test_rejects_bad_pairs_and_pilot_groups(self):
        for mode in ("missing", "duplicate", "one_group", "wrong_split", "negative_tokens", "bool_tokens"):
            rows = copy.deepcopy(fixture())
            if mode == "missing":
                rows.pop()
            elif mode == "duplicate":
                rows.append(rows[0])
            elif mode == "one_group":
                for row in rows:
                    row["template_group"] = "shared-pilot"
            elif mode == "wrong_split":
                rows[0]["split"] = "train"
            elif mode == "negative_tokens":
                rows[0]["input_tokens"] = -1
            else:
                rows[0]["input_tokens"] = True
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                analysis.analyze(rows, 100)


if __name__ == "__main__":
    unittest.main()
