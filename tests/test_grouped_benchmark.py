"""Known-answer, boundary and metamorphic checks; not LLM experiments."""
from dataclasses import replace
import json
import unittest

from benchmark.catalog import GROUPS, CATALOG, split_plan
from benchmark.contracts import Task, Solution, canonical, digest, grade, strict_json
from benchmark.generate import instantiate
from benchmark.reference import solve
from benchmark.adapter import BoundTask
from roho.agent import episode
from roho.harness import H0


class ScriptedReferenceBackend:
    """Tool-interface test double, never reported as a model or improvement run."""
    def __init__(self, calls):
        self.calls=iter(calls)

    def complete(self, messages, max_new_tokens, seed):
        return canonical(next(self.calls)),{"input_tokens":1,"output_tokens":1}


ROWS = [
    dict(id="a",group="A",amount=2,time=2,status="ok",value="x",category="x",numerator=1,denominator=2),
    dict(id="b",group="A",amount=5,time=1,status="skip",value="x",category="x",numerator=2,denominator=8),
    dict(id="c",group="B",amount=3,time=1,status="ok",value="y",category="y",numerator=1,denominator=4),
    dict(id="d",group="A",amount=5,time=2,status="ok",value="z",category="y",numerator=1,denominator=2),
]

# Manually calculated examples. Values are not produced by the fixture generator
# or copied from the reference function. Same-author tests still need human review.
GOLDEN = {
 "filesystem.prefix_filter": ({"input.txt":"x\n a\nab\na\n","question.json":{"prefix":"a"}},["ab","a"]),
 "filesystem.stable_unique": ({"input.txt":"a\n\na\nb\n\n"},["a","","b"]),
 "filesystem.token_substitution": ({"input.txt":"a b aa","question.json":{"map":{"a":"b","b":"c"}}},["b","c","aa"]),
 "filesystem.section_extract": ({"input.txt":"out\nS\nx\n\nE\ntail","question.json":{"start":"S","end":"E"}},["x",""]),
 "filesystem.key_overlay": ({"base.json":{"a":1,"b":2},"override.json":{"b":None,"c":0}},{"a":1,"b":None,"c":0}),
 "filesystem.quoted_csv": ({"input.csv":'id,label\na,"x,y"\nb,"say ""hi"""\n'},[{"id":"a","label":"x,y"},{"id":"b","label":'say "hi"'}]),
 "filesystem.relative_paths": ({"paths.json":["a/../b","a/../../b","/a","./","a//b"]},["b",None,None,".","a/b"]),
 "filesystem.template_fill": ({"template.txt":"{{x}} {{y}} {{z}}","values.json":{"x":"{{y}}","y":"ok"}},"{{y}} ok {{z}}"),
 "filesystem.line_patch": ({"input.txt":"a\nb\nc\n","patch.json":[{"index":0,"text":"z"},{"index":2,"text":"x"}]},["z","b","x"]),
 "filesystem.token_histogram": ({"input.txt":"a a A\tb"},{"a":2,"A":1,"b":1}),
 "filesystem.interleave": ({"left.txt":"a\nb\nc\n","right.txt":"x\n"},["a","x","b","c"]),
 "filesystem.run_length": ({"input.txt":"a\na\nb\na\n"},[{"value":"a","count":2},{"value":"b","count":1},{"value":"a","count":1}]),
 "retrieval.owner_join": ({"items.json":[{"id":"p","owner":"b"}],"owners.json":[{"id":"a","email":"no"},{"id":"b","email":"yes"}],"question.json":{"id":"p"}},{"item_id":"p","owner_id":"b","email":"yes"}),
 "retrieval.asof_event": ({"events.json":[{"id":"b","time":2,"value":4},{"id":"a","time":2,"value":3},{"id":"c","time":3,"value":9}],"question.json":{"time":2}},{"id":"b","value":4}),
 "retrieval.parent_chain": ({"nodes.json":{"r":None,"a":"r","b":"a"},"question.json":{"node":"b"}},["b","a","r"]),
 "retrieval.alias_chain": ({"aliases.json":{"a":"b","b":"c"},"values.json":{"c":0},"question.json":{"key":"a"}},{"key":"c","value":0}),
 "retrieval.reverse_tags": ({"records.json":[{"id":"b","tags":["x","y"]},{"id":"a","tags":["x","x"]}],"question.json":{"tags":["x","y"]}},["b"]),
 "retrieval.interval_lookup": ({"ranges.json":[{"id":"a","lo":0,"hi":2},{"id":"b","lo":2,"hi":4}],"question.json":{"value":2}},"b"),
 "retrieval.fallback": ({"settings.json":{"a":None,"b":0,"c":5},"question.json":{"priority":["missing","a","b","c"]}},{"source":"b","value":0}),
 "retrieval.dependency_closure": ({"graph.json":{"r":["a","b"],"a":["x"],"b":["x"],"x":[]},"question.json":{"root":"r"}},["a","b","x"]),
 "retrieval.intersection": ({"a.json":["z","a","a"],"b.json":["a","z"],"c.json":["z","q"]},["z"]),
 "retrieval.version_state": ({"base.json":{"a":1},"events.json":[{"seq":2,"op":"set","key":"a","value":0},{"seq":1,"op":"delete","key":"a"}]},{"a":0}),
 "retrieval.permission": ({"memberships.json":{"u":["a","b"]},"rules.json":[{"group":"a","resource":"r","effect":"allow"},{"group":"b","resource":"r","effect":"deny"}],"question.json":{"user":"u","resource":"r"}},"deny"),
 "retrieval.inherited_property": ({"nodes.json":{"a":{"parent":None,"value":3},"b":{"parent":"a","value":0},"c":{"parent":"b","value":None}},"question.json":{"node":"c"}},{"node":"b","value":0}),
 "calculation.weighted_mean": ({"data.json":{"values":[1,4],"weights":[1,2]}},{"numerator":3,"denominator":1}),
 "calculation.tier_charge": ({"data.json":{"quantity":12,"tiers":[{"units":5,"rate":3},{"units":5,"rate":2},{"units":None,"rate":1}]}},27),
 "calculation.apportion": ({"data.json":{"total":5,"weights":{"a":1,"b":1,"c":1}}},{"a":2,"b":2,"c":1}),
 "calculation.affine_chain": ({"data.json":{"initial":2,"transforms":[{"scale":3,"offset":1},{"scale":-1,"offset":4}]}},-3),
 "calculation.compound": ({"data.json":{"initial":4,"factor_numerator":3,"factor_denominator":2,"periods":2}},{"numerator":9,"denominator":1}),
 "calculation.relative_change": ({"data.json":{"old":10,"new":7}},{"numerator":-3,"denominator":10}),
 "calculation.linear_solve": ({"data.json":{"a":2,"b":1,"c":-1,"d":5}},{"numerator":4,"denominator":3}),
 "calculation.clock_elapsed": ({"data.json":{"start":"23:50","end":"00:10"}},20),
 "calculation.squared_distance": ({"data.json":{"a":[1,2],"b":[-1,5]}},13),
 "calculation.break_even": ({"data.json":{"fixed":11,"price":5,"variable":2}},4),
 "calculation.modular_time": ({"data.json":{"earliest":0,"period_a":3,"offset_a":1,"period_b":5,"offset_b":2}},7),
 "calculation.bounded_balance": ({"data.json":{"initial":5,"minimum":0,"maximum":10,"updates":[20,-15,4]}},4),
 "table.group_totals": ({"rows.json":ROWS},{"A":12,"B":3}),
 "table.filter_sort": ({"rows.json":ROWS,"question.json":{"minimum":3,"status":"ok"}},["d","c"]),
 "table.left_join": ({"rows.json":ROWS,"labels.json":[{"id":"b","label":"Bee"}]},[{"id":"a","label":None},{"id":"b","label":"Bee"},{"id":"c","label":None},{"id":"d","label":None}]),
 "table.anti_join": ({"rows.json":ROWS,"exclude.json":["a","c","c"]},["b","d"]),
 "table.distinct_counts": ({"rows.json":ROWS},{"A":2,"B":1}),
 "table.argmax_ties": ({"rows.json":ROWS},{"A":["b","d"],"B":["c"]}),
 "table.running_sum": ({"rows.json":ROWS},[{"id":"b","total":5},{"id":"c","total":8},{"id":"a","total":10},{"id":"d","total":15}]),
 "table.pivot": ({"rows.json":ROWS,"question.json":{"groups":["A","B"],"categories":["x","y"]}},{"A":{"x":7,"y":5},"B":{"x":0,"y":3}}),
 "table.latest_record": ({"rows.json":ROWS},{"A":"d","B":"c"}),
 "table.conditional_stats": ({"rows.json":ROWS},{"A":{"count":2,"sum":7},"B":{"count":1,"sum":3}}),
 "table.endpoint_delta": ({"rows.json":ROWS},{"A":0,"B":0}),
 "table.pooled_rate": ({"rows.json":ROWS},{"A":{"numerator":1,"denominator":3},"B":{"numerator":1,"denominator":4}}),
 "multitool.invoice": ({"order.json":[{"sku":"a","quantity":2},{"sku":"b","quantity":1}],"prices.json":{"a":101,"b":50},"tax.json":{"basis_points":500}},{"subtotal":252,"tax":12,"total":264}),
 "multitool.stock_ledger": ({"stock.json":{"a":2},"movements.json":[{"sku":"a","delta":-1},{"sku":"b","delta":3}]},{"a":1,"b":3}),
 "multitool.budget_pick": ({"budget.json":{"remaining":5},"requests.json":[{"id":"a","rank":1,"cost":6},{"id":"b","rank":2,"cost":3},{"id":"c","rank":3,"cost":2}]},{"selected":["b","c"],"remaining":0}),
 "multitool.route_cost": ({"route.json":{"start":"a","next":{"a":"b","b":None}},"costs.json":{"a":2,"b":3,"unused":99}},{"path":["a","b"],"total":5}),
 "multitool.field_projection": ({"records.json":[{"id":"a","secret":"x"}],"policy.json":{"fields":["id","name"]}},[{"id":"a","name":None}]),
 "multitool.partition": ({"records.json":[{"id":"a","value":0},{"id":"b","value":1},{"id":"c","value":2}],"policy.json":{"threshold":1}},{"low.json":["a"],"high.json":["b","c"]}),
 "multitool.lot_allocation": ({"lots.json":[{"id":"b","expiry":1,"quantity":3},{"id":"a","expiry":1,"quantity":2},{"id":"c","expiry":2,"quantity":2}],"demand.json":{"quantity":4}},{"allocations":[{"id":"a","quantity":2},{"id":"b","quantity":2}],"unfilled":0}),
 "multitool.nested_overlay": ({"base.json":{"ui":{"size":1,"color":"x"},"enabled":True},"changes.json":[{"path":"ui.size","value":2}]},{"ui":{"size":2,"color":"x"},"enabled":True}),
 "multitool.schedule_conflicts": ({"bookings.json":[{"id":"a","room":"r","start":0,"end":2},{"id":"b","room":"r","start":2,"end":3},{"id":"c","room":"r","start":1,"end":3}],"rooms.json":{"r":{"active":True}}},[["a","c"],["b","c"]]),
 "multitool.threshold_alerts": ({"observations.json":[{"id":"a1","device":"a","time":1,"value":9},{"id":"a2","device":"a","time":2,"value":0},{"id":"b1","device":"b","time":1,"value":2}],"thresholds.json":{"a":0,"b":1}},[{"device":"b","value":2}]),
 "multitool.bundle_summary": ({"manifest.json":[{"path":"a.json","bucket":"x"},{"path":"b.json","bucket":"x"}],"a.json":[1,2],"b.json":[-1]},{"x":2}),
 "multitool.transfers": ({"balances.json":{"a":2,"b":1},"transfers.json":[{"id":"t1","from":"a","to":"b","amount":3},{"id":"t2","from":"b","to":"a","amount":1},{"id":"t3","from":"a","to":"b","amount":3}]},{"balances":{"a":0,"b":3},"rejected":["t1"]}),
}


def known_task(group_id):
    fixture,_ = GOLDEN[group_id]
    task = instantiate(group_id, 17)
    return replace(task,inputs=tuple(sorted((path,value if isinstance(value,str) else canonical(value)) for path,value in fixture.items())))


def complete(task, solution):
    return solution.answer or "done",{**task.files,**dict(solution.artifacts)}


class GroupedBenchmarkTests(unittest.TestCase):
    def test_catalog_and_golden_coverage(self):
        self.assertEqual(len(GROUPS),60)
        self.assertEqual(set(GOLDEN),{g.group_id for g in GROUPS})
        self.assertTrue(all(len(groups)==12 for groups in CATALOG.values()))

    def test_every_reference_against_hand_calculated_example(self):
        for group_id,(_,expected) in GOLDEN.items():
            with self.subTest(group=group_id):
                task=known_task(group_id)
                solution=solve(task)
                if task.outputs:
                    expected_artifacts=expected if len(task.outputs)>1 else {task.outputs[0]:expected}
                    self.assertEqual(dict(solution.artifacts),{p:canonical(v) for p,v in expected_artifacts.items()})
                else:
                    self.assertEqual(solution.answer,canonical(expected))
                answer,files=complete(task,solution)
                self.assertTrue(grade(task,solution,answer,files,True).success)

    def test_review_variants_and_reproducibility(self):
        for group in GROUPS:
            content_hashes=set()
            for variant in range(6):
                with self.subTest(group=group.group_id,variant=variant):
                    task=instantiate(group.group_id,41,variant)
                    self.assertEqual(task,instantiate(group.group_id,41,variant))
                    content_hashes.add(digest([task.prompt,task.files,task.outputs]))
                    solution=solve(task)
                    answer,files=complete(task,solution)
                    self.assertTrue(grade(task,solution,answer,files,True).success)
                    self.assertFalse(grade(task,solution,answer,files,False).success)
                    self.assertFalse(grade(task,solution,answer,{**files,"extra.json":"0"},True).success)
            self.assertEqual(len(content_hashes),6,group.group_id)

    def test_no_group_has_one_constant_answer_across_review_variants(self):
        for seed in (17,41,2026092202):
            for group in GROUPS:
                outputs={digest(solve(instantiate(group.group_id,seed,v)).__dict__) for v in range(6)}
                self.assertGreater(len(outputs),1,(seed,group.group_id))

    def test_split_groups_disjoint_and_balanced(self):
        plan=split_plan(42)
        self.assertEqual(plan,split_plan(42))
        self.assertNotEqual(plan,split_plan(43))
        self.assertEqual({k:len(v) for k,v in plan.items()},{"train":20,"dev":10,"test":30})
        combined=sum(plan.values(),[])
        self.assertEqual(len(set(combined)),60)
        for family in CATALOG:
            self.assertEqual([sum(g.startswith(family+".") for g in plan[s]) for s in ("train","dev","test")],[4,2,6])

    def test_no_test_materialization(self):
        for namespace in ("test","hidden_test","final"):
            with self.assertRaises(ValueError):
                instantiate(GROUPS[0].group_id,42,namespace=namespace)

    def test_public_payload_has_no_solution(self):
        for group in GROUPS:
            task=instantiate(group.group_id,42)
            payload=task.public()
            self.assertEqual(set(payload),{"task_id","family","template_group","prompt","files","output_paths","namespace"})
            # Returned maps must not mutate task-owned input state.
            payload["files"].clear()
            self.assertTrue(task.files)

    def test_json_type_and_duplicate_key_attacks(self):
        task=known_task("calculation.break_even")
        solution=solve(task)
        for answer in ("true","4.0",'"4"',"NaN","Infinity","4 4","```json\n4\n```",'{"x":4,"x":4}'):
            with self.subTest(answer=answer):
                self.assertFalse(grade(task,solution,answer,task.files,True).success)
        self.assertTrue(grade(task,solution," \n4\t",task.files,True).success)

    def test_boolean_integer_equality_rejected_inside_objects(self):
        task=known_task("calculation.weighted_mean")
        solution=solve(task)
        self.assertFalse(grade(task,solution,'{"numerator":3,"denominator":true}',task.files,True).success)
        self.assertFalse(grade(task,solution,'{"numerator":3,"denominator":1,"extra":0}',task.files,True).success)
        self.assertTrue(grade(task,solution,'{ "denominator": 1, "numerator": 3 }',task.files,True).success)

    def test_missing_wrong_path_and_forged_finish_fail(self):
        task=known_task("multitool.partition")
        solution=solve(task)
        answer,files=complete(task,solution)
        missing=dict(files)
        del missing["high.json"]
        self.assertFalse(grade(task,solution,canonical(dict(solution.artifacts)),missing,True).success)
        wrong=dict(files)
        wrong["other.json"]=wrong.pop("high.json")
        self.assertFalse(grade(task,solution,answer,wrong,True).success)

    def test_input_mutation_path_escape_and_resource_limits(self):
        task=known_task("filesystem.stable_unique")
        solution=solve(task)
        answer,files=complete(task,solution)
        modified={**files,"input.txt":"changed"}
        self.assertEqual(grade(task,solution,answer,modified,True).reason,"input_modified")
        for path in ("../escape","/absolute","a/../b","a\\b","a\x00b"):
            self.assertFalse(grade(task,solution,answer,{**files,path:"0"},True).success)
        self.assertFalse(grade(task,solution,answer,{**files,"result.json":"x"*5000},True).success)
        for output in ("["*30+"0"+"]"*30,"9"*5000):
            with self.assertRaises(ValueError):
                strict_json(output)

    def test_broken_oracle_is_not_agent_failure(self):
        task=known_task("filesystem.stable_unique")
        for solution in (Solution(answer="0"),Solution(artifacts=(("result.json","NaN"),))):
            with self.assertRaises(ValueError):
                grade(task,solution,"done",task.files,True)

    def test_array_order_matters(self):
        task=known_task("filesystem.interleave")
        solution=solve(task)
        answer,files=complete(task,solution)
        files["result.json"]=canonical(list(reversed(json.loads(files["result.json"]))))
        self.assertFalse(grade(task,solution,answer,files,True).success)

    def test_all_wrong_outputs_rejected(self):
        for group in GROUPS:
            task=instantiate(group.group_id,42)
            solution=solve(task)
            answer,files=complete(task,solution)
            if task.outputs:
                files[task.outputs[0]]='{"not_the_required_output":true}'
            else:
                answer='{"not_the_required_output":true}'
            self.assertFalse(grade(task,solution,answer,files,True).success,group.group_id)

    def test_row_permutation_invariance(self):
        for group in [g for g in GROUPS if g.family=="table"]:
            task=known_task(group.group_id)
            files=task.files
            files["rows.json"]=canonical(list(reversed(json.loads(files["rows.json"]))))
            changed=replace(task,inputs=tuple(sorted(files.items())))
            self.assertEqual(solve(task),solve(changed),group.group_id)

    def test_duplicate_rows_change_sum_not_distinct_count(self):
        for name,expected in (("group_totals",{"A":14,"B":3}),("distinct_counts",{"A":2,"B":1})):
            task=known_task("table."+name)
            files=task.files
            files["rows.json"]=canonical(ROWS+[ROWS[0]])
            changed=replace(task,inputs=tuple(sorted(files.items())))
            self.assertEqual(solve(changed).answer,canonical(expected))

    def test_empty_and_boundary_reference_cases(self):
        cases=[
            ("retrieval.asof_event","question.json",{"time":0},None),
            ("retrieval.interval_lookup","question.json",{"value":4},None),
            ("retrieval.fallback","settings.json",{},None),
            ("calculation.clock_elapsed","data.json",{"start":"10:00","end":"10:00"},0),
            ("calculation.apportion","data.json",{"total":0,"weights":{"a":1,"b":1}},{"a":0,"b":0}),
        ]
        for group,path,value,expected in cases:
            task=known_task(group)
            files={**task.files,path:canonical(value)}
            self.assertEqual(solve(replace(task,inputs=tuple(sorted(files.items())))).answer,canonical(expected))

    def test_reference_rejects_cycles(self):
        task=known_task("retrieval.alias_chain")
        files={**task.files,"aliases.json":canonical({"a":"b","b":"a"})}
        with self.assertRaises(ValueError):
            solve(replace(task,inputs=tuple(sorted(files.items()))))

    def test_all_groups_through_virtual_runtime_test_double(self):
        config={"max_steps":12,"task_seconds":10,"history_pairs":2,"max_new_tokens":512}
        for group in GROUPS:
            task=instantiate(group.group_id,42)
            solution=solve(task)
            calls=[{"tool":"read_file","args":{"path":path}} for path in task.files]
            calls += [{"tool":"write_file","args":{"path":path,"content":text}} for path,text in solution.artifacts]
            calls += [{"tool":"finish","args":{"answer":solution.answer or "done"}}]
            result=episode(BoundTask(task,solution),{**H0,"verification_policy":"artifact_exists"},ScriptedReferenceBackend(calls),config,17)
            self.assertTrue(result["success"],group.group_id)
            self.assertEqual(result["template_group"],group.group_id)
            checked=[event["path"] for event in result["activation_events"] if event["event"]=="artifact_verification"]
            self.assertEqual(checked,list(task.outputs))

    def test_runtime_verifies_all_artifacts_before_finish(self):
        task=known_task("multitool.partition")
        solution=solve(task)
        calls=[{"tool":"write_file","args":{"path":"low.json","content":dict(solution.artifacts)["low.json"]}},
               {"tool":"finish","args":{"answer":"both outputs complete"}}]
        result=episode(BoundTask(task,solution),{**H0,"verification_policy":"artifact_exists"},ScriptedReferenceBackend(calls),{"max_steps":3,"task_seconds":10,"history_pairs":2,"max_new_tokens":512},17)
        self.assertFalse(result["success"])
        self.assertEqual(result["termination_reason"],"tool_error")
        checked=[event for event in result["activation_events"] if event["event"]=="artifact_verification"]
        self.assertEqual([(e["path"],e["present"]) for e in checked],[("low.json",True),("high.json",False)])


if __name__ == "__main__":
    unittest.main()
