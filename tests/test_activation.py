"""Observable runtime-path tests; scripted responses are not model evidence."""
import copy
import unittest

from roho.agent import episode
from roho.benchmark import Task
from roho.common import canonical
from roho.harness import H0


class Scripted:
    def __init__(self, actions):
        self.actions = iter(actions)
    def complete(self, messages, *args):
        return canonical(next(self.actions)), {"input_tokens": len(canonical(messages)), "output_tokens": 1}


CONFIG = {"max_steps": 6, "history_pairs": 2, "max_new_tokens": 192, "task_seconds": 120}


class ActivationTests(unittest.TestCase):
    def test_order_alias_is_visible(self):
        task = Task("train-0", "test", "test", "Answer 1", {}, "1")
        for policy, changed in (("standard", False), ("read_first", False), ("calculate_first", True)):
            harness = {**H0, "tool_policy": policy}
            row = episode(task, harness, Scripted([{"tool": "finish", "args": {"answer": "1"}}]), CONFIG, 1)
            self.assertEqual(row["activation_events"][1]["differs_from_standard"], changed)
            self.assertTrue(row["success"])

    def test_context_memory_and_raw_model_evidence(self):
        task = Task("train-0", "test", "test", "Read then answer 1", {"input.txt": "1"}, "1")
        actions = [{"tool": "read_file", "args": {"path": "input.txt"}}] * 3 + [{"tool": "finish", "args": {"answer": "1"}}]
        harness = {**H0, "context_policy": "preserve_first", "memory_policy": "last_results"}
        row = episode(task, harness, Scripted(actions), CONFIG, 1)
        names = [e["event"] for e in row["activation_events"]]
        self.assertEqual(names.count("memory_injected"), 3)
        self.assertEqual(names.count("history_selection"), 1)
        self.assertEqual(len(row["model_events"]), 4)
        self.assertEqual(row["output_tokens"], sum(e["usage"]["output_tokens"] for e in row["model_events"]))
        self.assertTrue(row["success"])

    def test_verification_and_recovery_paths(self):
        task = Task("train-0", "test", "test", "Write output.txt containing 1", {}, "1", "output.txt")
        actions = [{"tool": "finish", "args": {"answer": "1"}},
                   {"tool": "write_file", "args": {"path": "output.txt", "content": "1"}},
                   {"tool": "finish", "args": {"answer": "1"}}]
        harness = {**H0, "verification_policy": "artifact_exists", "recovery_policy": 1}
        row = episode(task, harness, Scripted(actions), CONFIG, 1)
        checks = [e["present"] for e in row["activation_events"] if e["event"] == "artifact_verification"]
        self.assertEqual(checks, [False, True])
        self.assertEqual(sum(e["event"] == "recovery_continued" for e in row["activation_events"]), 1)
        self.assertTrue(row["success"])

    def test_missing_artifact_cannot_pass_by_skipping_internal_verifier(self):
        task = Task("train-0", "test", "test", "Write output.txt containing 1", {}, "1", "output.txt")
        row = episode(task, H0, Scripted([{"tool": "finish", "args": {"answer": "1"}}]), CONFIG, 1)
        self.assertFalse(row["success"])
        self.assertFalse(any(e["event"] == "artifact_verification" for e in row["activation_events"]))


if __name__ == "__main__":
    unittest.main()
