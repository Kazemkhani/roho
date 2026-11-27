"""Public fixture recipes. No labels or reference-solver imports.

Only review/train/dev instantiation is permitted until a separate final-test
custody and freeze workflow is implemented. Review fixtures are never main tests.
"""
import csv
import io
import random
from .catalog import BY_ID
from .contracts import Task, canonical, digest


def instantiate(group_id, seed, variant=0, namespace="review"):
    if namespace not in ("review", "train", "dev"):
        raise ValueError("Final-test materialization is not enabled")
    if type(variant) is not int or not 0 <= variant < 6 or type(seed) is not int:
        raise ValueError("Integer seed and variant in [0,5] required")
    group = BY_ID[group_id]
    rng = random.Random(f"roho-grouped-draft-v1:{group_id}:{namespace}:{seed}:{variant}")
    # Disjoint value bands prevent accidental duplicate fixtures within a group.
    n = 2 + variant * 4 + rng.randrange(4)
    inputs, outputs = {}, ()

    def data(path, value):
        inputs[path] = canonical(value)

    def question(value):
        data("question.json", value)

    family, name = group.family, group.name
    if family == "filesystem":
        outputs = ("result.json",)
        if name == "prefix_filter":
            inputs["input.txt"] = f"drop:{n}\nkeep:{n+1}\n keep:indented\nkeep:{n+2}\n"
            question({"prefix": "keep:"})
            instruction = "Read input.txt and question.json. Select lines starting with the literal prefix at character zero. Write the selected strings in original order as a JSON array to result.json."
        elif name == "stable_unique":
            inputs["input.txt"] = f"red{n}\nblue\nred{n}\n\nblue\ngreen\n"
            instruction = "Read input.txt. Treat LF-separated lines as values, including internal blank lines but excluding a trailing LF terminator. Remove repeated complete lines, retaining first occurrences. Write the resulting JSON array to result.json."
        elif name == "token_substitution":
            inputs["input.txt"] = f"red blue red red{n} green"
            question({"map": {"red": "blue", "blue": "green"}})
            instruction = "Split input.txt on whitespace. Replace each original token once using question.json map; leave other tokens unchanged. Do not recursively replace replacements. Write the token array to result.json."
        elif name == "section_extract":
            inputs["input.txt"] = f"outside\nBEGIN\nvalue{n}\n\nEND\nafter\n"
            question({"start": "BEGIN", "end": "END"})
            instruction = "Extract the lines strictly between the unique exact start and end marker lines named in question.json from input.txt. Preserve blank lines. Write the JSON array to result.json."
        elif name == "key_overlay":
            data("base.json", {"a": n, "b": 0, "empty": ""})
            data("override.json", {"b": n + 1, "c": None})
            instruction = "Merge the JSON objects base.json and override.json. Override wins for any duplicate key, including null or zero values. Write the merged object to result.json."
        elif name == "quoted_csv":
            buf = io.StringIO(newline="")
            writer = csv.writer(buf, lineterminator="\n")
            writer.writerows([["id", "label"], [f"r{n}", 'a,b'], ["r2", 'say "yes"']])
            inputs["input.csv"] = buf.getvalue()
            instruction = "Parse input.csv using standard CSV quoting: quoted commas are inside fields and doubled quotes represent one quote. First row is header. Write an array of objects with the header keys to result.json; keep all values strings."
        elif name == "relative_paths":
            data("paths.json", [f"a{n}/x/../y", "./a//b", "../escape", "a/../../escape", "a/..", "/absolute"])
            instruction = "Normalize each string in paths.json as a relative POSIX path. Remove empty and dot segments; dot-dot removes one previous segment. Return null for an absolute path or any attempted root escape; return '.' for an empty result. Write an ordered JSON array to result.json."
        elif name == "template_fill":
            inputs["template.txt"] = "Hello {{name}}; badge={{badge}}; missing={{missing}}"
            data("values.json", {"name": f"user{n}", "badge": "{{name}}"})
            instruction = "Substitute known {{key}} placeholders in template.txt using values.json, in a single pass over the original template. Leave unknown placeholders unchanged; do not expand inserted text. Write the resulting JSON string to result.json."
        elif name == "line_patch":
            inputs["input.txt"] = f"old{n}\nkeep\nlast\n"
            data("patch.json", [{"index": 0, "text": f"new{n}"}, {"index": 2, "text": "done"}])
            instruction = "Apply patch.json replacements to zero-based original lines of input.txt simultaneously. A trailing LF is a terminator, not another line. Write the complete resulting line array to result.json."
        elif name == "token_histogram":
            inputs["input.txt"] = f"a a B a{n}\nB b"
            instruction = "Count whitespace-delimited tokens in input.txt, case-sensitively. Write an object from token to integer count to result.json."
        elif name == "interleave":
            inputs["left.txt"] = f"L{n}\nL2\nL3\n"
            inputs["right.txt"] = "R1\nR2\n"
            instruction = "Read left.txt and right.txt as line arrays, excluding trailing LF terminators. Interleave left then right, retaining any tail from the longer file. Write the JSON array to result.json."
        else:
            inputs["input.txt"] = f"x{n}\nx{n}\ny\ny\ny\nx{n}\n"
            instruction = "Read input.txt as lines, excluding a trailing LF terminator. Encode each maximal adjacent run as {value:string,count:integer}; preserve run order. Write the JSON array to result.json."
    elif family == "retrieval":
        if name == "owner_join":
            data("items.json", [{"id":"p1","owner":"u2"},{"id":"p2","owner":"u1"}])
            data("owners.json", [{"id":"u1","email":f"u{n}@example.invalid"},{"id":"u2","email":"other@example.invalid"}])
            question({"id":"p2"})
            instruction = "Find the item id specified by question.json in items.json, then its owner in owners.json. Return {item_id,owner_id,email}, all strings."
        elif name == "asof_event":
            data("events.json", [{"id":"a","time":2,"value":n},{"id":"b","time":5,"value":n+1},{"id":"c","time":5,"value":n+2},{"id":"d","time":9,"value":99}])
            question({"time": 5 if variant % 2 == 0 else 1})
            instruction = "Among events.json rows with time <= question.json time, choose greatest time, breaking ties by lexicographically greatest id. Return {id,value}; return null if none."
        elif name == "parent_chain":
            nodes = {"root":None}
            for j in range(variant+2):
                nodes[f"n{n}-{j}"] = "root" if j == 0 else f"n{n}-{j-1}"
            data("nodes.json", nodes)
            question({"node":f"n{n}-{variant+1}"})
            instruction = "In nodes.json each node maps to its parent, with null at root. From question.json node, return the ordered array of node ids up to and including root."
        elif name == "alias_chain":
            data("aliases.json", {"start":"middle","middle":"end","spare":"end"})
            data("values.json", {"end":n,"other":n+2})
            question({"key":"start"})
            instruction = "Follow question.json key through aliases.json until a key is absent there. Look up that terminal key in values.json. Return {key,value}, using null if the terminal value is missing."
        elif name == "reverse_tags":
            data("records.json", [{"id":f"a{n}","tags":["x","y"]},{"id":f"b{n}","tags":["x"]},{"id":f"c{n}","tags":["y","x","x"]}])
            question({"tags":["x","y"] if variant % 2 == 0 else ["z"]})
            instruction = "Return sorted record ids from records.json whose tags contain every requested tag in question.json. Duplicated tags do not change membership."
        elif name == "interval_lookup":
            data("ranges.json", [{"id":"early","lo":0,"hi":n},{"id":"late","lo":n,"hi":2*n}])
            question({"value":n if variant % 2 == 0 else 2*n})
            instruction = "Find the ranges.json interval containing question.json value under lo <= value < hi. Intervals are disjoint. Return its id string, or null if no match."
        elif name == "fallback":
            data("settings.json", {"specific":None,"team":0 if variant % 2 == 0 else "","global":n})
            question({"priority":["specific","missing","team","global"]})
            instruction = "Follow question.json priority in order through settings.json. Skip absent and null values only; zero and empty string are valid. Return {source,value} for the first valid entry, or null."
        elif name == "dependency_closure":
            graph = {"app":["a","b"],"a":["common"],"b":["common",f"leaf{n}"],"common":[],f"leaf{n}":[]}
            for j in range(variant):
                graph[f"leaf{n}"].append(f"extra{j}")
                graph[f"extra{j}"] = []
            data("graph.json", graph)
            question({"root":"app"})
            instruction = "From question.json root, find all transitive dependencies in the acyclic graph.json. Exclude root, deduplicate and return lexicographically sorted ids."
        elif name == "intersection":
            data("a.json", [f"k{n}","shared","shared","only-a"])
            data("b.json", ["shared",f"k{n}","only-b"])
            data("c.json", ["shared","only-c",f"k{n}"])
            instruction = "Return the sorted unique strings present in all three arrays a.json, b.json and c.json."
        elif name == "version_state":
            data("base.json", {"a":n,"b":2})
            data("events.json", [{"seq":3,"op":"set","key":"a","value":0},{"seq":1,"op":"set","key":"c","value":n+2},{"seq":2,"op":"delete","key":"b"}])
            instruction = "Start with base.json. Apply events.json in ascending seq order: set replaces/adds key, delete removes it if present. Return the final object."
        elif name == "permission":
            data("memberships.json", {f"user{n}":["reader","blocked"]})
            data("rules.json", [{"group":"reader","resource":f"report{n}","effect":"allow"},{"group":"blocked","resource":f"report{n}","effect":"deny"},{"group":"reader","resource":"other","effect":"allow"}])
            question({"user":f"user{n}","resource":f"report{n}" if variant % 2 == 0 else "other"})
            instruction = "For question.json user/resource, find rules for that user's groups. Any matching deny overrides allow; otherwise allow if any matching allow, else deny. Return the string 'allow' or 'deny'."
        else:
            data("nodes.json", {"root":{"parent":None,"value":n},"a":{"parent":"root","value":0 if variant%2==0 else n},"b":{"parent":"a","value":None},"leaf":{"parent":"b","value":None}})
            question({"node":"leaf"})
            instruction = "Starting at question.json node in nodes.json, climb parents until the nearest non-null value, including zero. Return {node,value}; null if none."
    elif family == "calculation":
        if name == "weighted_mean":
            data("data.json", {"values":[n,n+3,-2],"weights":[1,2,3]})
            instruction = "Compute sum(value*weight)/sum(weight) from paired data.json arrays."
        elif name == "tier_charge":
            data("data.json", {"quantity":n+10,"tiers":[{"units":5,"rate":3},{"units":5,"rate":2},{"units":None,"rate":1}]})
            instruction = "In data.json tiers apply marginally in order: charge the first units at its rate, next units at its rate, and remaining units at the null/unlimited tier. Return total integer charge."
        elif name == "apportion":
            data("data.json", {"total":n,"weights":{"a":1,"b":1,"c":1}})
            instruction = "Allocate data.json total nonnegative integer units proportional to weights. Floor each exact quota, then distribute remaining units by descending fractional remainder, ties by ascending id. Return an object of id to integer allocation."
        elif name == "affine_chain":
            data("data.json", {"initial":n,"transforms":[{"scale":2,"offset":-3},{"scale":-1,"offset":5},{"scale":3,"offset":1}]})
            instruction = "Apply data.json transforms in listed order: current = current*scale + offset, starting at initial. Return the final integer."
        elif name == "compound":
            data("data.json", {"initial":n,"factor_numerator":3,"factor_denominator":2,"periods":3})
            instruction = "Compute data.json initial multiplied by (factor_numerator/factor_denominator) raised to periods."
        elif name == "relative_change":
            data("data.json", {"old":n+3,"new":n-1})
            instruction = "Compute (new-old)/old from data.json, not percentage points."
        elif name == "linear_solve":
            data("data.json", {"a":n,"b":3,"c":-2,"d":n+7})
            instruction = "Solve a*x+b = c*x+d for x using data.json coefficients."
        elif name == "clock_elapsed":
            data("data.json", {"start":f"23:{n:02}","end":f"00:{n//2:02}"})
            instruction = "Compute forward elapsed whole minutes from data.json start to end on a 24-hour clock, crossing midnight if needed. Equal times mean zero. Return an integer."
        elif name == "squared_distance":
            data("data.json", {"a":[n,-2,1],"b":[1,3,n]})
            instruction = "Compute sum of squared coordinate differences between data.json vectors a and b. Do not take a square root. Return an integer."
        elif name == "break_even":
            data("data.json", {"fixed":n*5,"price":7,"variable":3})
            instruction = "Find the smallest nonnegative integer units for which units*(price-variable) >= fixed using data.json. Return an integer."
        elif name == "modular_time":
            data("data.json", {"earliest":n,"period_a":3,"offset_a":1,"period_b":5,"offset_b":2})
            instruction = "Find the smallest integer t >= earliest in data.json such that t mod period_a = offset_a and t mod period_b = offset_b. Return an integer."
        else:
            data("data.json", {"initial":n,"minimum":0,"maximum":n+10,"updates":[3*n,-2*n,n//2]})
            instruction = "Starting at initial in data.json, add each update and immediately clamp to [minimum,maximum] before the next update. Return the final integer."
        if name in {"weighted_mean","compound","relative_change","linear_solve"}:
            instruction += " Return {numerator:integer,denominator:positive integer} in lowest terms; zero must be 0/1."
    elif family == "table":
        offsets,times=[0,2,2,-1,2,0],[3,1,1,2,2,3]
        rng.shuffle(offsets)
        rng.shuffle(times)
        rows=[{"id":f"r{n}-{i}","group":"A" if i%2==0 else "B",
               "amount":n+offsets[i]*(variant+1),"time":times[i],
               "status":"ok" if i%3 else "skip","value":f"v{i%(1+variant%3)}",
               "category":["x","y","x","x","x","y"][i],
               "numerator":i+1+variant,"denominator":(i+1)*2+n} for i in range(6)]
        data("rows.json",rows)
        if name == "group_totals":
            instruction="Group rows.json by group and sum amount. Return an object from group to integer total."
        elif name == "filter_sort":
            question({"minimum":n+variant,"status":"ok"})
            instruction="Filter rows.json to amount >= question.json minimum and matching status. Sort by descending amount then ascending id. Return the ordered id array."
        elif name == "left_join":
            data("labels.json",[{"id":rows[0]["id"],"label":"zero"},{"id":rows[2]["id"],"label":"two"}])
            instruction="Left-join rows.json to labels.json by id. Return {id,label} objects sorted by id, with null label for unmatched rows."
        elif name == "anti_join":
            data("exclude.json",[rows[0]["id"],rows[2]["id"],rows[2]["id"],"absent"])
            instruction="Return sorted ids in rows.json that are not present in exclude.json."
        elif name == "distinct_counts":
            instruction="For each group in rows.json, count distinct value strings. Return an object mapping group to integer count."
        elif name == "argmax_ties":
            instruction="Within each group in rows.json, find maximal amount and retain all tied ids. Return an object from group to ascending id array."
        elif name == "running_sum":
            instruction="Sort rows.json by ascending time then id. Compute running total of amount across that entire order. Return ordered {id,total} objects."
        elif name == "pivot":
            question({"groups":["A","B"],"categories":["x","y"]})
            instruction="Sum rows.json amount for each group/category pair specified by question.json. Return {group:{category:integer total}}, including zero for missing pairs."
        elif name == "latest_record":
            instruction="For each group in rows.json choose greatest time, breaking ties by lexicographically greatest id. Return an object from group to chosen id."
        elif name == "conditional_stats":
            instruction="For each group appearing in rows.json, consider only status='ok'. Return {group:{count:integer,sum:integer}}; include zero totals if no eligible rows."
        elif name == "endpoint_delta":
            instruction="Within each group in rows.json sort by ascending time then id. Return {group: last amount minus first amount}. A one-row group has delta zero."
        else:
            instruction="For each group in rows.json, compute sum(numerator)/sum(denominator), not mean of row rates. Return {group:{numerator,denominator}} in lowest terms with positive denominators."
    else:
        outputs=("result.json",)
        if name == "invoice":
            data("order.json",[{"sku":"a","quantity":2},{"sku":"b","quantity":3}])
            data("prices.json",{"a":n*100,"b":125})
            data("tax.json",{"basis_points":500})
            instruction="Join order.json quantities to prices.json integer cents. Sum line costs to subtotal. Tax is subtotal*tax.json basis_points/10000 rounded down to whole cents. Write {subtotal,tax,total} to result.json."
        elif name == "stock_ledger":
            data("stock.json",{"a":n,"b":10})
            data("movements.json",[{"sku":"b","delta":-3},{"sku":"a","delta":2},{"sku":"c","delta":4}])
            instruction="Apply all signed movements.json deltas to stock.json; new SKUs start at zero. Write the final SKU-to-integer balance object to result.json."
        elif name == "budget_pick":
            data("budget.json",{"remaining":n+5})
            data("requests.json",[{"id":"a","rank":1,"cost":n+6},{"id":"b","rank":2,"cost":n},{"id":"c","rank":3,"cost":1+variant}])
            instruction="Consider requests.json by ascending rank then id, starting with budget.json remaining. Select each affordable request and subtract cost; skip others and continue. Write {selected:ordered id array,remaining:integer} to result.json."
        elif name == "route_cost":
            data("route.json",{"start":"a","next":{"a":"c","c":"b","b":None}})
            data("costs.json",{"a":n,"b":2,"c":3,"unused":99})
            instruction="Follow route.json start/next until null. Join visited nodes to costs.json. Write {path:ordered node array,total:sum of visited costs} to result.json."
        elif name == "field_projection":
            data("records.json",[{"id":"a","name":f"user{n}","secret":"synthetic-only"},{"id":"b","secret":"not-real"}])
            data("policy.json",{"fields":["id","name"]})
            instruction="Project records.json onto only the fields in policy.json, preserving record order and using null for absent fields. Write the array to result.json. No other keys may remain."
        elif name == "partition":
            data("records.json",[{"id":f"a{n}","value":n-1},{"id":f"b{n}","value":n},{"id":f"c{n}","value":n+(1 if variant%2==0 else -2)}])
            data("policy.json",{"threshold":n})
            outputs=("low.json","high.json")
            instruction="Partition records.json ids by policy.json threshold: value < threshold goes to low.json; value >= threshold goes to high.json. Write a sorted JSON id array to each file."
        elif name == "lot_allocation":
            data("lots.json",[{"id":"c","expiry":3,"quantity":10},{"id":"b","expiry":1,"quantity":3},{"id":"a","expiry":1,"quantity":2}])
            data("demand.json",{"quantity":n+4})
            instruction="Allocate demand.json quantity from lots.json sorted by ascending expiry then id. Take up to each lot's quantity until demand is met; omit zero takes. Write {allocations:[{id,quantity}],unfilled:integer} to result.json."
        elif name == "nested_overlay":
            data("base.json",{"ui":{"size":n,"color":"blue"},"enabled":True})
            data("changes.json",[{"path":"ui.size","value":n+1},{"path":"ui.label","value":"new"}])
            instruction="Apply changes.json in order to base.json, interpreting dot-separated path segments as object keys, creating missing intermediate objects. Preserve unrelated keys. Write the final object to result.json."
        elif name == "schedule_conflicts":
            data("bookings.json",[{"id":f"a{n}","room":"r1","start":0,"end":n},{"id":f"b{n}","room":"r1","start":n,"end":n+3},{"id":f"c{n}","room":"r1","start":n-variant%2,"end":n+1},{"id":f"d{n}","room":"r2","start":0,"end":n}])
            data("rooms.json",{"r1":{"active":True},"r2":{"active":False}})
            instruction="For active rooms in rooms.json, find pairs of bookings.json in the same room whose half-open [start,end) intervals overlap. Touching endpoints do not overlap. Write sorted pairs [smaller id,larger id], sorted lexicographically, to result.json."
        elif name == "threshold_alerts":
            data("observations.json",[{"id":"o1","device":"a","time":1,"value":99},{"id":"o2","device":"a","time":2,"value":n},{"id":"o3","device":"b","time":1,"value":n+1}])
            data("thresholds.json",{"a":n,"b":n})
            instruction="Choose each device's latest observation in observations.json by time then greatest id. Alert only when value is strictly greater than its thresholds.json value. Write sorted {device,value} records to result.json."
        elif name == "bundle_summary":
            data("manifest.json",[{"path":"part-a.json","bucket":"x"},{"path":"part-b.json","bucket":"y"},{"path":"part-c.json","bucket":"x"}])
            for path, values in [("part-a.json",[n,1]),("part-b.json",[2,-1]),("part-c.json",[3,4])]:
                data(path,values)
            instruction="Read each JSON integer-array file listed in manifest.json. Sum its elements into the stated bucket. Write the bucket-to-integer-total object to result.json."
        else:
            data("balances.json",{"a":n,"b":2})
            data("transfers.json",[{"id":"t1","from":"a","to":"b","amount":n+1},{"id":"t2","from":"b","to":"a","amount":1},{"id":"t3","from":"a","to":"b","amount":n+1}])
            instruction="Apply transfers.json in listed order to balances.json. Reject a transfer if its source lacks funds; otherwise subtract/add amount. Write {balances:final account object,rejected:ordered rejected transfer ids} to result.json."
    task_id=f"{namespace}:{group_id}:{digest([seed,variant])[:12]}"
    return Task(task_id,family,group_id,instruction,tuple(sorted(inputs.items())),outputs,namespace)
