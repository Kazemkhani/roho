"""Independent analysis helper tests; not part of the already frozen GPU source."""
import importlib.util
import io
from pathlib import Path
import unittest
import warnings
import zipfile


spec = importlib.util.spec_from_file_location(
    "contract_audit", Path(__file__).resolve().parents[1] / "scripts/audit_contract_smoke.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class ContractAuditTests(unittest.TestCase):
    def test_summary(self):
        rows = [{"task_id": "a", "success": True, "input_tokens": 2, "output_tokens": 4},
                {"task_id": "b", "success": False, "input_tokens": 8, "output_tokens": 2}]
        self.assertEqual(audit.summary(rows), {"n": 2, "success": .5, "mean_tokens": 8})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            audit.summary(rows + rows)

    def test_pairing_and_zero_denominator(self):
        parent = [{"task_id": "a", "success": False}]
        self.assertEqual(audit.retention(parent, parent), {"lost": 0, "previously_solved": 0, "rate": None})
        with self.assertRaisesRegex(ValueError, "pairing"):
            audit.retention(parent, [{"task_id": "b", "success": False}])
        parent[0]["success"] = True
        self.assertEqual(audit.retention(parent, [{"task_id": "a", "success": False}])["rate"], 1)

    def test_archive_paths_and_duplicates(self):
        for names in (["../state.json"], ["state.json", "state.json"], ["/state.json"]):
            buffer = io.BytesIO()
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                with zipfile.ZipFile(buffer, "w") as archive:
                    for name in names:
                        archive.writestr(name, "{}")
            with self.assertRaises(ValueError):
                audit.load_members(buffer.getvalue())

    def test_hash_and_mismatch(self):
        self.assertEqual(audit.digest({"b": 2, "a": 1}), audit.digest({"a": 1, "b": 2}))
        with self.assertRaisesRegex(ValueError, "mismatch"):
            audit.equal_summary({"success": .6}, {"success": .8}, "corruption")

    def test_independent_diagnosis_parser(self):
        self.assertEqual(audit.diagnosis_from_raw('{"failure_class":"planning"}'), ("planning", "valid"))
        self.assertEqual(audit.diagnosis_from_raw('{"failure_class":"unknown"}'), ("unknown", "abstained"))
        self.assertEqual(audit.diagnosis_from_raw('{"failure_class":[]}'), ("unknown", "invalid_label"))
        self.assertEqual(audit.diagnosis_from_raw('[]'), ("unknown", "invalid_json"))


if __name__ == "__main__":
    unittest.main()
