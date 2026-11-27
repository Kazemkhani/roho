"""Reference algorithms implemented separately from fixture recipes.

These are evaluator-side oracles, never optimizer proposals or agent behavior.
Separate implementation by the same author/assistant is NOT independent review.
"""
from collections import Counter, defaultdict
import copy
import csv
from fractions import Fraction
import io
import itertools
import re
from .contracts import Solution, canonical


def solve(task):
    import json
    files = task.files
    read = lambda path: json.loads(files[path])
    family, name = task.group_id.split(".", 1)
    q = read("question.json") if "question.json" in files else {}
    output = None
    artifacts = None
    if family == "filesystem":
        if name == "prefix_filter":
            output = [line for line in files["input.txt"].splitlines() if line.startswith(q["prefix"])]
        elif name == "stable_unique":
            output = list(dict.fromkeys(files["input.txt"].splitlines()))
        elif name == "token_substitution":
            output = [q["map"].get(token, token) for token in files["input.txt"].split()]
        elif name == "section_extract":
            lines = files["input.txt"].splitlines()
            output = lines[lines.index(q["start"])+1:lines.index(q["end"])]
        elif name == "key_overlay":
            output = {**read("base.json"), **read("override.json")}
        elif name == "quoted_csv":
            output = list(csv.DictReader(io.StringIO(files["input.csv"])))
        elif name == "relative_paths":
            output = []
            for path in read("paths.json"):
                segments, invalid = [], path.startswith("/")
                for segment in path.split("/"):
                    if segment in ("", "."):
                        continue
                    if segment == "..":
                        if segments:
                            segments.pop()
                        else:
                            invalid = True
                    else:
                        segments.append(segment)
                output.append(None if invalid else "/".join(segments) or ".")
        elif name == "template_fill":
            values = read("values.json")
            output = re.sub(r"\{\{([^{}]+)\}\}", lambda match: values.get(match[1],match[0]), files["template.txt"])
        elif name == "line_patch":
            output = files["input.txt"].splitlines()
            for patch in read("patch.json"):
                output[patch["index"]] = patch["text"]
        elif name == "token_histogram":
            output = dict(Counter(files["input.txt"].split()))
        elif name == "interleave":
            sentinel = object()
            pairs = itertools.zip_longest(files["left.txt"].splitlines(),files["right.txt"].splitlines(),fillvalue=sentinel)
            output = [line for pair in pairs for line in pair if line is not sentinel]
        elif name == "run_length":
            output = [{"value":value,"count":sum(1 for _ in run)} for value,run in itertools.groupby(files["input.txt"].splitlines())]
        else:
            raise ValueError("Unknown reference group")
    elif family == "retrieval":
        if name == "owner_join":
            item = next(row for row in read("items.json") if row["id"] == q["id"])
            owner = next(row for row in read("owners.json") if row["id"] == item["owner"])
            output = {"item_id":item["id"],"owner_id":owner["id"],"email":owner["email"]}
        elif name == "asof_event":
            rows = [r for r in read("events.json") if r["time"] <= q["time"]]
            row = max(rows,key=lambda r:(r["time"],r["id"])) if rows else None
            output = {"id":row["id"],"value":row["value"]} if row else None
        elif name == "parent_chain":
            nodes, current, output = read("nodes.json"),q["node"],[]
            while current is not None:
                if current in output:
                    raise ValueError("Cyclic reference fixture")
                output.append(current)
                current = nodes[current]
        elif name == "alias_chain":
            aliases, current, seen = read("aliases.json"),q["key"],set()
            while current in aliases:
                if current in seen:
                    raise ValueError("Cyclic aliases")
                seen.add(current)
                current = aliases[current]
            output = {"key":current,"value":read("values.json").get(current)}
        elif name == "reverse_tags":
            output = sorted(r["id"] for r in read("records.json") if set(q["tags"]) <= set(r["tags"]))
        elif name == "interval_lookup":
            matches = [r["id"] for r in read("ranges.json") if r["lo"] <= q["value"] < r["hi"]]
            if len(matches) > 1:
                raise ValueError("Overlapping reference intervals")
            output = matches[0] if matches else None
        elif name == "fallback":
            settings = read("settings.json")
            output = next(({"source":key,"value":settings[key]} for key in q["priority"] if settings.get(key) is not None),None)
        elif name == "dependency_closure":
            graph, seen, queue = read("graph.json"),set(),[q["root"]]
            while queue:
                current = queue.pop()
                if current not in seen:
                    seen.add(current)
                    queue.extend(graph[current])
            output = sorted(seen - {q["root"]})
        elif name == "intersection":
            output = sorted(set(read("a.json")) & set(read("b.json")) & set(read("c.json")))
        elif name == "version_state":
            output = read("base.json")
            for event in sorted(read("events.json"),key=lambda r:r["seq"]):
                if event["op"] == "delete":
                    output.pop(event["key"],None)
                else:
                    output[event["key"]] = event["value"]
        elif name == "permission":
            groups = read("memberships.json")[q["user"]]
            effects = {r["effect"] for r in read("rules.json") if r["group"] in groups and r["resource"] == q["resource"]}
            output = "allow" if "allow" in effects and "deny" not in effects else "deny"
        elif name == "inherited_property":
            nodes,current,seen = read("nodes.json"),q["node"],set()
            while current is not None:
                if current in seen:
                    raise ValueError("Cyclic inheritance")
                seen.add(current)
                if nodes[current]["value"] is not None:
                    output = {"node":current,"value":nodes[current]["value"]}
                    break
                current = nodes[current]["parent"]
        else:
            raise ValueError("Unknown reference group")
    elif family == "calculation":
        d = read("data.json")
        if name == "weighted_mean":
            output = Fraction(sum(v*w for v,w in zip(d["values"],d["weights"])),sum(d["weights"]))
        elif name == "tier_charge":
            remaining,output = d["quantity"],0
            for tier in d["tiers"]:
                take = remaining if tier["units"] is None else min(remaining,tier["units"])
                output += take*tier["rate"]
                remaining -= take
        elif name == "apportion":
            quotas = {key:Fraction(d["total"]*weight,sum(d["weights"].values())) for key,weight in d["weights"].items()}
            output = {key:value.numerator//value.denominator for key,value in quotas.items()}
            rank = sorted(quotas,key=lambda key:(-(quotas[key]-output[key]),key))
            for key in rank[:d["total"]-sum(output.values())]:
                output[key] += 1
        elif name == "affine_chain":
            output = d["initial"]
            for transform in d["transforms"]:
                output = output*transform["scale"]+transform["offset"]
        elif name == "compound":
            output = d["initial"] * Fraction(d["factor_numerator"],d["factor_denominator"])**d["periods"]
        elif name == "relative_change":
            output = Fraction(d["new"]-d["old"],d["old"])
        elif name == "linear_solve":
            output = Fraction(d["d"]-d["b"],d["a"]-d["c"])
        elif name == "clock_elapsed":
            minutes = lambda s: int(s[:2])*60+int(s[3:])
            output = (minutes(d["end"])-minutes(d["start"])) % 1440
        elif name == "squared_distance":
            output = sum((a-b)**2 for a,b in zip(d["a"],d["b"]))
        elif name == "break_even":
            margin = d["price"]-d["variable"]
            output = max(0,(d["fixed"]+margin-1)//margin)
        elif name == "modular_time":
            output = next(t for t in range(d["earliest"],d["earliest"]+d["period_a"]*d["period_b"]) if t%d["period_a"]==d["offset_a"] and t%d["period_b"]==d["offset_b"])
        elif name == "bounded_balance":
            output = d["initial"]
            for delta in d["updates"]:
                output = min(d["maximum"],max(d["minimum"],output+delta))
        else:
            raise ValueError("Unknown reference group")
        if isinstance(output,Fraction):
            output = {"numerator":output.numerator,"denominator":output.denominator}
    elif family == "table":
        rows = read("rows.json")
        groups = defaultdict(list)
        for row in rows:
            groups[row["group"]].append(row)
        if name == "group_totals":
            output = {key:sum(r["amount"] for r in group) for key,group in groups.items()}
        elif name == "filter_sort":
            selected = [r for r in rows if r["amount"]>=q["minimum"] and r["status"]==q["status"]]
            output = [r["id"] for r in sorted(selected,key=lambda r:(-r["amount"],r["id"]))]
        elif name == "left_join":
            labels = {r["id"]:r["label"] for r in read("labels.json")}
            output = [{"id":r["id"],"label":labels.get(r["id"])} for r in sorted(rows,key=lambda r:r["id"])]
        elif name == "anti_join":
            output = sorted(r["id"] for r in rows if r["id"] not in set(read("exclude.json")))
        elif name == "distinct_counts":
            output = {key:len({r["value"] for r in group}) for key,group in groups.items()}
        elif name == "argmax_ties":
            output = {key:sorted(r["id"] for r in group if r["amount"]==max(x["amount"] for x in group)) for key,group in groups.items()}
        elif name == "running_sum":
            output,total = [],0
            for row in sorted(rows,key=lambda r:(r["time"],r["id"])):
                total += row["amount"]
                output.append({"id":row["id"],"total":total})
        elif name == "pivot":
            output = {group:{category:sum(r["amount"] for r in rows if r["group"]==group and r["category"]==category) for category in q["categories"]} for group in q["groups"]}
        elif name == "latest_record":
            output = {key:max(group,key=lambda r:(r["time"],r["id"]))["id"] for key,group in groups.items()}
        elif name == "conditional_stats":
            output = {key:{"count":sum(r["status"]=="ok" for r in group),"sum":sum(r["amount"] for r in group if r["status"]=="ok")} for key,group in groups.items()}
        elif name == "endpoint_delta":
            output = {}
            for key,group in groups.items():
                ordered = sorted(group,key=lambda r:(r["time"],r["id"]))
                output[key] = ordered[-1]["amount"]-ordered[0]["amount"]
        elif name == "pooled_rate":
            output = {}
            for key,group in groups.items():
                fraction = Fraction(sum(r["numerator"] for r in group),sum(r["denominator"] for r in group))
                output[key] = {"numerator":fraction.numerator,"denominator":fraction.denominator}
        else:
            raise ValueError("Unknown reference group")
    elif family == "multitool":
        if name == "invoice":
            prices = read("prices.json")
            subtotal = sum(r["quantity"]*prices[r["sku"]] for r in read("order.json"))
            tax = subtotal*read("tax.json")["basis_points"]//10000
            output = {"subtotal":subtotal,"tax":tax,"total":subtotal+tax}
        elif name == "stock_ledger":
            output = read("stock.json")
            for row in read("movements.json"):
                output[row["sku"]] = output.get(row["sku"],0)+row["delta"]
        elif name == "budget_pick":
            remaining,selected = read("budget.json")["remaining"],[]
            for row in sorted(read("requests.json"),key=lambda r:(r["rank"],r["id"])):
                if row["cost"] <= remaining:
                    selected.append(row["id"])
                    remaining -= row["cost"]
            output = {"selected":selected,"remaining":remaining}
        elif name == "route_cost":
            route,costs,path = read("route.json"),read("costs.json"),[]
            current = route["start"]
            while current is not None:
                if current in path:
                    raise ValueError("Cyclic route")
                path.append(current)
                current = route["next"][current]
            output = {"path":path,"total":sum(costs[key] for key in path)}
        elif name == "field_projection":
            fields = read("policy.json")["fields"]
            output = [{key:r.get(key) for key in fields} for r in read("records.json")]
        elif name == "partition":
            threshold = read("policy.json")["threshold"]
            rows = read("records.json")
            artifacts = {"low.json":sorted(r["id"] for r in rows if r["value"]<threshold),
                         "high.json":sorted(r["id"] for r in rows if r["value"]>=threshold)}
        elif name == "lot_allocation":
            remaining,allocations = read("demand.json")["quantity"],[]
            for row in sorted(read("lots.json"),key=lambda r:(r["expiry"],r["id"])):
                take = min(remaining,row["quantity"])
                if take:
                    allocations.append({"id":row["id"],"quantity":take})
                remaining -= take
            output = {"allocations":allocations,"unfilled":remaining}
        elif name == "nested_overlay":
            output = copy.deepcopy(read("base.json"))
            for change in read("changes.json"):
                segments = change["path"].split(".")
                target = output
                for segment in segments[:-1]:
                    target = target.setdefault(segment,{})
                target[segments[-1]] = change["value"]
        elif name == "schedule_conflicts":
            rooms,rows = read("rooms.json"),read("bookings.json")
            output = sorted(sorted((a["id"],b["id"])) for a,b in itertools.combinations(rows,2)
                            if a["room"]==b["room"] and rooms[a["room"]]["active"]
                            and max(a["start"],b["start"])<min(a["end"],b["end"]))
        elif name == "threshold_alerts":
            latest,thresholds = {},read("thresholds.json")
            for row in sorted(read("observations.json"),key=lambda r:(r["time"],r["id"])):
                latest[row["device"]] = row
            output = [{"device":key,"value":row["value"]} for key,row in sorted(latest.items()) if row["value"]>thresholds[key]]
        elif name == "bundle_summary":
            output = {}
            for entry in read("manifest.json"):
                key = entry["bucket"]
                output[key] = output.get(key,0)+sum(read(entry["path"]))
        elif name == "transfers":
            balances,rejected = read("balances.json"),[]
            for row in read("transfers.json"):
                if balances[row["from"]] < row["amount"]:
                    rejected.append(row["id"])
                else:
                    balances[row["from"]] -= row["amount"]
                    balances[row["to"]] += row["amount"]
            output = {"balances":balances,"rejected":rejected}
        else:
            raise ValueError("Unknown reference group")
    else:
        raise ValueError("Unknown reference family")
    if task.outputs:
        artifacts = artifacts if artifacts is not None else {task.outputs[0]:output}
        return Solution(artifacts=tuple((path,canonical(value)) for path,value in sorted(artifacts.items())))
    return Solution(answer=canonical(output))
