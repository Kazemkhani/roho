"""Synthetic consistency attacks, never empirical final-test observations."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from roho.provenance import (VERSION, digest, seal_batch, strict_loads,
                             validate_manifest, verify_batch, verify_rows)
from scripts.analyze_paired import analysis_source_hash

ROOT=Path(__file__).resolve().parents[1]
sha=lambda text:hashlib.sha256(text.encode()).hexdigest()


def fixture():
    manifest={"version":VERSION,"stage":"software_fixture","study_id":"synthetic-provenance-test",
              "runtime_source_sha256":sha("source"),"evaluator_sha256":sha("evaluator"),
              "model_manifest_sha256":sha("not-a-real-model"),"analysis_sha256":analysis_source_hash(),
              "protocol_sha256":sha("software-contract"),"benchmark_review_sha256":sha("no-human-review-claimed"),
              "arms":["A","C","D"],"search_seeds":[1,2],"attempt_seeds":{"1":[8,9],"2":[10,11]},
              "final_harness_sha256":{str(s):{a:sha("H0" if a=="A" else f"{s}-{a}") for a in "ACD"} for s in (1,2)},
              "test_tasks":[{"task_id":f"t{i}","family":"synthetic","template_group":f"g{i}","task_sha256":sha(f"task-{i}")} for i in range(4)],
              "analysis":{"bootstrap_replicates":100,"bootstrap_seed":91,"success_noninferiority_margin":.05,
                          "max_token_ratio":1.10,"interval":"paired_family_cluster_percentile_95"}}
    freeze=validate_manifest(manifest)
    rows=[]
    for seed in manifest["search_seeds"]:
        for arm in manifest["arms"]:
            for task in manifest["test_tasks"]:
                for attempt in manifest["attempt_seeds"][str(seed)]:
                    rows.append({**task,"arm":arm,"search_seed":seed,"attempt_seed":attempt,
                                 "split":"test","success":arm!="C","input_tokens":10,"output_tokens":2,
                                 "freeze_sha256":freeze,"harness_sha256":manifest["final_harness_sha256"][str(seed)][arm],
                                 **{k:manifest[k] for k in ("runtime_source_sha256","evaluator_sha256","model_manifest_sha256")}})
    return manifest,rows,freeze


class ProvenanceTests(unittest.TestCase):
    def test_exact_coverage_and_stable_seal(self):
        manifest,rows,freeze=fixture()
        receipt=verify_rows(rows,manifest,freeze,analysis_source_hash())
        self.assertEqual(receipt["records"],48)
        self.assertEqual(receipt["stage"],"software_fixture")
        seal=seal_batch(rows,manifest,freeze)
        self.assertEqual(verify_batch(list(reversed(rows)),manifest,freeze,seal),verify_batch(rows,manifest,freeze,seal))

    def test_omitting_same_task_from_every_arm_is_detected(self):
        manifest,rows,freeze=fixture()
        rows=[r for r in rows if r["task_id"]!="t0"]
        with self.assertRaisesRegex(ValueError,"Missing prespecified"):
            verify_rows(rows,manifest,freeze)

    def test_missing_whole_arm_seed_or_attempt_is_detected(self):
        for field,value in (("arm","D"),("search_seed",2),("attempt_seed",9)):
            manifest,rows,freeze=fixture()
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,"Missing prespecified"):
                verify_rows([r for r in rows if r[field]!=value],manifest,freeze)

    def test_duplicate_and_unplanned_records_are_detected(self):
        manifest,rows,freeze=fixture()
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            verify_rows(rows+[rows[0]],manifest,freeze)
        for field,value in (("arm","B"),("search_seed",3),("task_id","unknown"),("attempt_seed",0)):
            changed=copy.deepcopy(rows)
            changed[0][field]=value
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,"outside frozen"):
                verify_rows(changed,manifest,freeze)

    def test_model_source_harness_and_task_identity_tampering(self):
        for field in ("runtime_source_sha256","evaluator_sha256","model_manifest_sha256",
                      "harness_sha256","task_sha256","freeze_sha256"):
            manifest,rows,freeze=fixture()
            rows[0][field]=sha("tampered")
            with self.subTest(field=field),self.assertRaises(ValueError):
                verify_rows(rows,manifest,freeze)

    def test_group_and_family_relabeling_rejected(self):
        for field in ("family","template_group"):
            manifest,rows,freeze=fixture()
            for row in rows:
                row[field]="renamed"
            with self.assertRaisesRegex(ValueError,"task identity"):
                verify_rows(rows,manifest,freeze)

    def test_manifest_replacement_cannot_use_retained_freeze(self):
        manifest,rows,freeze=fixture()
        manifest["analysis"]["max_token_ratio"]=2
        with self.assertRaisesRegex(ValueError,"retained freeze"):
            verify_rows(rows,manifest,freeze)

    def test_analysis_code_change_rejected(self):
        manifest,rows,freeze=fixture()
        with self.assertRaisesRegex(ValueError,"Analysis source changed"):
            verify_rows(rows,manifest,freeze,sha("new-analysis-code"))

    def test_collection_seal_detects_changed_success_and_cost(self):
        for field,value in (("success",False),("input_tokens",11),("output_tokens",3)):
            manifest,rows,freeze=fixture()
            seal=seal_batch(rows,manifest,freeze)
            rows[0][field]=value
            # Identity consistency alone cannot authenticate an outcome.
            self.assertEqual(verify_rows(rows,manifest,freeze)["records"],48)
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,"collection seal"):
                verify_batch(rows,manifest,freeze,seal)

    def test_strict_schema_and_numeric_types(self):
        for field,value in (("input_tokens",True),("output_tokens",-1),("success",1),("split","dev"),
                            ("expected_answer","must-not-enter-analysis")):
            manifest,rows,freeze=fixture()
            rows[0][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                verify_rows(rows,manifest,freeze)

    def test_manifest_bad_shapes_and_settings(self):
        for mode in ("duplicate_task","duplicate_arm","nonstring_arm","missing_harness","different_h0",
                     "duplicate_seed","bool_seed","unequal_repeats","nan_margin","bad_hash","extra_field"):
            manifest,_,_=fixture()
            if mode=="duplicate_task":manifest["test_tasks"].append(manifest["test_tasks"][0])
            elif mode=="duplicate_arm":manifest["arms"].append("D")
            elif mode=="nonstring_arm":manifest["arms"][0]={}
            elif mode=="missing_harness":del manifest["final_harness_sha256"]["1"]["D"]
            elif mode=="different_h0":manifest["final_harness_sha256"]["2"]["A"]=sha("different")
            elif mode=="duplicate_seed":manifest["search_seeds"]=[1,1]
            elif mode=="bool_seed":manifest["search_seeds"]=[True,2]
            elif mode=="unequal_repeats":manifest["attempt_seeds"]["2"]=[10]
            elif mode=="nan_margin":manifest["analysis"]["max_token_ratio"]=float("nan")
            elif mode=="bad_hash":manifest["evaluator_sha256"]="not-a-hash"
            else:manifest["private_answers"]={}
            with self.subTest(mode=mode),self.assertRaises(ValueError):validate_manifest(manifest)

    def test_duplicate_json_keys_and_nonfinite_json_rejected(self):
        for text in ('{"a":1,"a":2}','{"value":NaN}','{"value":Infinity}'):
            with self.assertRaises(ValueError):strict_loads(text)

    def test_cli_requires_bound_inputs_and_labels_software_fixture(self):
        manifest,rows,freeze=fixture()
        with tempfile.TemporaryDirectory(prefix="roho-analysis-fixture-") as temp:
            directory=Path(temp)
            paths={name:directory/name for name in ("manifest.json","rows.jsonl","seal.json","analysis.json")}
            paths["manifest.json"].write_text(json.dumps(manifest))
            paths["rows.jsonl"].write_text("\n".join(json.dumps(row) for row in rows)+"\n")
            paths["seal.json"].write_text(json.dumps(seal_batch(rows,manifest,freeze)))
            command=[sys.executable,str(ROOT/"scripts/analyze_paired.py"),str(paths["rows.jsonl"]),
                     "--out",str(paths["analysis.json"])]
            unbound=subprocess.run(command,capture_output=True,text=True)
            self.assertNotEqual(unbound.returncode,0)
            self.assertFalse(paths["analysis.json"].exists())
            subprocess.run(command+["--manifest",str(paths["manifest.json"]),"--batch-seal",str(paths["seal.json"]),
                           "--expected-freeze-sha",freeze],check=True,capture_output=True,text=True)
            result=json.loads(paths["analysis.json"].read_text())
            self.assertEqual(result["evidence_scope"],"software fixture; not empirical research")
            self.assertEqual(result["provenance"]["records"],48)
            self.assertEqual(result["bootstrap_replicates"],100)


if __name__=="__main__":
    unittest.main()
