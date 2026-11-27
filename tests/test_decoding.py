"""Finite-language boundary tests independent of GPU/model quality."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from roho.backend import Backend, MockBackend
from roho.common import canonical, read_json, write_json
from roho.decoding import FiniteChoices
from roho.experiment import run, validate_config
from roho.harness import H0, MASKS


class FiniteChoicesTests(unittest.TestCase):
    def test_exact_language_including_abstention(self):
        choices = [canonical({"failure_class": label}) for label in sorted(MASKS)]
        sequences = [tuple(text.encode()) for text in choices]
        language = FiniteChoices(sequences, 256)
        stack, complete = [()], set()
        while stack:
            prefix = stack.pop()
            for token in language.allowed(prefix):
                if token == 256:
                    complete.add(bytes(prefix).decode())
                else:
                    stack.append(prefix + (token,))
        self.assertEqual(complete, set(choices))
        self.assertIn('{"failure_class":"unknown"}', complete)
        self.assertNotIn('{"failure_class":"tool_error"}', complete)

    def test_prefix_choice_can_finish_or_continue(self):
        language = FiniteChoices([[1, 2], [1, 2, 3]], 4)
        self.assertEqual(language.allowed([1, 2]), [3, 4])
        with self.assertRaisesRegex(ValueError, "outside"):
            language.allowed([7])

    def test_invalid_language(self):
        for sequences, eos in (([], 4), ([[]], 4), ([[1], [1]], 4), ([[True]], 4), ([[4]], 4), ([[1]], -1)):
            with self.subTest(sequences=sequences, eos=eos), self.assertRaises(ValueError):
                FiniteChoices(sequences, eos)

    def test_bad_decoder_invariant_is_metered(self):
        class Broken(MockBackend):
            def generate(self, *args, **kwargs):
                return 'unallowed', 9
        with tempfile.TemporaryDirectory() as tmp:
            backend = Broken(tmp)
            with self.assertRaisesRegex(RuntimeError, "metered"):
                backend.complete([{"role": "user", "content": "test"}], 20, 1, choices=["allowed"])
            self.assertEqual(len(backend.path.read_text().splitlines()), 1)
            self.assertEqual(len(list(Path(tmp).glob("decoder-failure-*.json"))), 1)

    def test_closed_decoder_does_not_force_a_patch(self):
        class Abstain(MockBackend):
            def generate(self, messages, max_new_tokens, seed, temperature, choices=None):
                if choices is not None:
                    text = '{"failure_class":"unknown"}'
                    assert text in choices
                    return text, len(text)
                if "ROHO_PROPOSE" in messages[0]["content"]:
                    raise AssertionError("Abstention must not produce a patch")
                return super().generate(messages, max_new_tokens, seed, temperature)
        root = Path(__file__).resolve().parents[1]
        config = read_json(root / "configs/kaggle-contract-smoke.json")
        config.update(arms=["A", "C"], classifier_decoder="finite-json-enum-v1")
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            cfg, out = Path(tmp) / "config.json", Path(tmp) / "run"
            write_json(cfg, config)
            with patch("roho.experiment.backend_for", side_effect=lambda root, *_: Abstain(root)):
                run(cfg, out, "mock")
            state = read_json(out / "state.json")
            self.assertEqual(state["arms"]["C"]["harness"], H0)
            self.assertFalse(state["proposals"])
            self.assertTrue(all(d["status"] == "abstained" for d in state["diagnoses"].values()))
            self.assertTrue(all(d["decoder"] == "finite-json-enum-v1" for d in state["diagnoses"].values()))
            config["classifier_decoder"] = "make_everything_pass"
            with self.assertRaises(ValueError):
                validate_config(config)


if __name__ == "__main__":
    unittest.main()
