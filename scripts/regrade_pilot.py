#!/usr/bin/env python3
"""Reconstruct pilot grades from fixture specifications and recorded actions.

Does not import the runtime/grader, execute archived code, or use an LLM judge.
This verifies the recorded output against the shared pilot task specification;
it is not an independent benchmark design review or proof of trace authenticity.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import random
import zipfile


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":")).encode()).hexdigest()


def fixtures(split, count, seed):
    """Independent transcription of the public pilot-v1 fixture specification."""
    randomizer = random.Random(f"roho-pilot-v1:{seed}:{split}")
    families = ["filesystem", "retrieval", "calculation", "table", "multitool"]
    out = []
    for index in range(count):
        kind = families[index % 5]
        numbers = [randomizer.randint(2, 40) for _ in range(3)]
        a, b, c = numbers
        files, output = {}, None
        if kind == "filesystem":
            original = randomizer.choice(["alpha", "bravo", "cider", "delta"]) + str(a)
            files = {"input.txt": original}
            prompt = "Read input.txt, convert its entire content to UPPERCASE, and write result.txt."
            expected, output = original.upper(), "result.txt"
        elif kind == "retrieval":
            records = [{"id": f"item-{j}", "value": randomizer.randint(10, 999)} for j in range(5)]
            target = randomizer.randrange(5)
            files = {"records.json": json.dumps(records)}
            prompt = f"Find the value for id item-{target} in records.json. Finish with only that integer as answer."
            expected = str(records[target]["value"])
        elif kind == "calculation":
            prompt = f"Calculate ({a} + {b}) * {c}. Finish with only the integer as answer."
            expected = str(a*c + b*c)
        elif kind == "table":
            records = [{"group": "A" if j % 2 else "B", "amount": randomizer.randint(1, 50)} for j in range(6)]
            files = {"table.json": json.dumps(records)}
            prompt = "In table.json, sum amount only for rows whose group is A. Finish with only the integer as answer."
            expected = str(records[1]["amount"] + records[3]["amount"] + records[5]["amount"])
        else:
            files = {"numbers.json": json.dumps({"values": numbers})}
            prompt = "Read numbers.json, sum values, and write only the integer total into total.txt."
            expected, output = str(a+b+c), "total.txt"
        out.append({"task_id": f"{split}-{index:04}", "family": kind,
            "template_group": kind + "-pilot-v1", "prompt": prompt, "files": files,
            "expected": expected, "output_path": output})
    return out


def regrade(row, task):
    if row["task_id"] != task["task_id"] or row["family"] != task["family"]:
        raise ValueError("Task identity mismatch")
    files = dict(task["files"])
    answer = ""
    finished = False
    for event in row["events"]:
        if finished:
            raise ValueError("Event recorded after finish")
        if "tool" not in event:
            continue  # Failed actions have no successful write/finish side effect.
        if event["tool"] == "write_file":
            args = event["args"]
            if set(args) != {"path", "content"}:
                raise ValueError("Invalid successful write keys")
            path, content = args["path"], args["content"]
            if not isinstance(path, str) or not path or len(path)>200 or "\\" in path:
                raise ValueError("Invalid successful write path")
            parsed = PurePosixPath(path)
            if parsed.is_absolute() or ".." in parsed.parts or str(parsed) != path:
                raise ValueError("Unsafe successful write")
            if not isinstance(content, str) or len(content)>4096 or len(files)>=20:
                raise ValueError("Invalid successful write content")
            if event["output"] != "written":
                raise ValueError("Write acknowledgment mismatch")
            files[path] = content
        elif event["tool"] == "finish":
            if set(event["args"]) != {"answer"} or not isinstance(event["args"]["answer"], (str, int)):
                raise ValueError("Invalid successful finish")
            answer, finished = str(event["args"]["answer"]), True
    if row["answer"] != answer:
        raise ValueError("Recorded answer disagrees with finish trace")
    if row["termination_reason"] == "finished" and not finished:
        raise ValueError("Finished status without finish action")
    observed = files.get(task["output_path"], "") if task["output_path"] else answer
    expected_success = row["termination_reason"] == "finished" and str(observed).strip() == task["expected"]
    if type(row["success"]) is not bool or row["success"] != expected_success:
        raise ValueError("Grade disagrees with reconstructed output")
    if "model_events" in row:
        for field in ("input_tokens", "output_tokens"):
            if row[field] != sum(e["usage"][field] for e in row["model_events"]):
                raise ValueError("Episode tokens disagree with its completed calls")
    return expected_success


def audit(path):
    with zipfile.ZipFile(path) as z:
        state = json.loads(z.read("state.json"))
        config = state["config"]
        tasks = {}
        split_hashes = {}
        for split, count in config["tasks"].items():
            items = fixtures(split, count, config["dataset_seed"])
            tasks.update({item["task_id"]: item for item in items})
            split_hashes[split] = canonical_hash(items)
        for split in ("train", "dev"):
            if split_hashes[split] != state["dataset_hashes"][split]:
                raise ValueError("Independently reconstructed fixture hash mismatch")
        if split_hashes["test"] != json.loads(z.read("test_opened.json"))["test_hash"]:
            raise ValueError("Final fixture hash mismatch")
        rows = [json.loads(z.read(n)) for n in z.namelist() if n.startswith("episodes/") and n.endswith(".json")]
    successes = sum(regrade(row, tasks[row["task_id"]]) for row in rows)
    return {"audit": "passed", "archive_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
            "episodes_regraded": len(rows), "recorded_successes_confirmed": successes,
            "per_call_episode_metering_checked": sum("model_events" in r for r in rows),
            "fixture_hashes": split_hashes,
            "limits": "Shared pilot specification; not independent task design, full tool replay, or trace-authenticity proof."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = json.dumps(audit(args.archive), indent=2) + "\n"
    if args.out:
        args.out.write_text(result)
    print(result, end="")
