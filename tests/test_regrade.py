import copy
import unittest
from scripts.regrade_pilot import fixtures, regrade


class RegradeTests(unittest.TestCase):
    def setUp(self):
        self.task = fixtures("test", 5, 8123)[0]
        self.row = {"task_id": self.task["task_id"], "family": self.task["family"],
            "events": [{"tool": "write_file", "args": {"path": "result.txt", "content": self.task["expected"]}, "output": "written"},
                       {"tool": "finish", "args": {"answer": "done"}, "output": "finished"}],
            "answer": "done", "termination_reason": "finished", "success": True}

    def test_correct_artifact_and_surrounding_whitespace(self):
        self.assertTrue(regrade(self.row, self.task))
        self.row["events"][0]["args"]["content"] += "\n"
        self.assertTrue(regrade(self.row, self.task))

    def test_wrong_output_not_success(self):
        self.row["events"][0]["args"]["content"] = "incorrect"
        with self.assertRaisesRegex(ValueError, "Grade"):
            regrade(self.row, self.task)
        self.row["success"] = False
        self.assertFalse(regrade(self.row, self.task))

    def test_missing_artifact_cannot_pass_via_final_answer(self):
        self.row["events"] = [self.row["events"][-1]]
        with self.assertRaisesRegex(ValueError, "Grade"):
            regrade(self.row, self.task)

    def test_timeout_after_correct_artifact_is_failure(self):
        self.row.update(termination_reason="time_limit", success=False)
        self.assertFalse(regrade(self.row, self.task))

    def test_no_post_finish_mutation(self):
        self.row["events"].append(copy.deepcopy(self.row["events"][0]))
        with self.assertRaisesRegex(ValueError, "after finish"):
            regrade(self.row, self.task)

    def test_path_escape_and_malformed_success_rejected(self):
        self.row["events"][0]["args"]["path"] = "../result.txt"
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            regrade(self.row, self.task)

    def test_per_call_tokens_reconcile(self):
        self.row.update(model_events=[{"usage": {"input_tokens": 12, "output_tokens": 4}}],
                        input_tokens=12, output_tokens=4)
        self.assertTrue(regrade(self.row, self.task))
        self.row["input_tokens"] = 11
        with self.assertRaisesRegex(ValueError, "tokens"):
            regrade(self.row, self.task)


if __name__ == "__main__":
    unittest.main()
