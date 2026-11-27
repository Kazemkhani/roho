"""Strict task contracts, independent of the pilot grader and mutable harness.

This module checks recorded outputs, not trace authenticity or process isolation.
Expected answers belong to the evaluator and are never part of Task.public().
"""
from dataclasses import dataclass
import hashlib
import json
from pathlib import PurePosixPath


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def safe_path(value):
    if (not isinstance(value, str) or not value or len(value) > 200 or "\\" in value
            or any(ord(char) < 32 for char in value)):
        raise ValueError("Invalid virtual path")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or str(path) != value or value == ".":
        raise ValueError("Noncanonical virtual path")
    return value


def strict_json(text):
    if not isinstance(text, str) or len(text.encode("utf-8")) > 8192:
        raise ValueError("Invalid output size/type")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result

    def no_constant(value):
        raise ValueError("Nonfinite number")

    value = json.loads(text, object_pairs_hook=pairs, parse_constant=no_constant)

    def check(item, depth=0):
        if depth > 24:
            raise ValueError("JSON nesting limit")
        if type(item) is float:
            raise ValueError("This benchmark uses integers and exact fractions, not floats")
        if type(item) is int and abs(item) > 10**12:
            raise ValueError("Integer bound")
        if isinstance(item, dict):
            for child in item.values():
                check(child, depth + 1)
        elif isinstance(item, list):
            for child in item:
                check(child, depth + 1)
    check(value)
    return value


def typed_equal(left, right):
    # Python considers True == 1: exact JSON contracts deliberately do not.
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(typed_equal(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(typed_equal(a, b) for a, b in zip(left, right))
    return left == right


@dataclass(frozen=True)
class Task:
    task_id: str
    family: str
    group_id: str
    instruction: str
    inputs: tuple[tuple[str, str], ...]
    outputs: tuple[str, ...] = ()
    namespace: str = "review"

    def __post_init__(self):
        if self.namespace not in ("review", "train", "dev"):
            raise ValueError("Protected test materialization is not enabled in this draft")
        if self.group_id.split(".",1)[0] != self.family or not self.task_id.startswith(self.namespace+":"):
            raise ValueError("Inconsistent task identity")
        paths = [safe_path(p) for p, _ in self.inputs]
        if len(set(paths)) != len(paths) or not paths or len(paths) > 12:
            raise ValueError("Input paths must be unique and bounded")
        if any(not isinstance(text, str) or len(text) > 4096 for _, text in self.inputs):
            raise ValueError("Invalid input text")
        if len(set(self.outputs)) != len(self.outputs) or len(self.outputs) > 3:
            raise ValueError("Invalid output paths")
        for path in self.outputs:
            safe_path(path)
            if path in paths:
                raise ValueError("Input files are immutable")

    @property
    def files(self):
        return dict(self.inputs)

    @property
    def prompt(self):
        ending = ("Write JSON to the specified output file(s), then call finish. "
                  "The finish answer is only an acknowledgement." if self.outputs else
                  "Call finish with only the requested JSON value as the answer string.")
        return (self.instruction + "\n" + ending +
                " Preserve every input byte. Create no files other than the specified outputs. "
                "JSON key order and insignificant whitespace do not matter; array order does. "
                "Use integers, not floating-point numbers. All identifiers and data are synthetic.")

    def public(self):
        return {"task_id": self.task_id, "family": self.family, "template_group": self.group_id,
                "prompt": self.prompt, "files": self.files, "output_paths": list(self.outputs),
                "namespace": self.namespace}


@dataclass(frozen=True)
class Solution:
    answer: str | None = None
    artifacts: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Grade:
    success: bool
    reason: str


def grade(task, solution, answer, files, finished):
    """Pure evaluator; failure reasons intentionally contain no expected values."""
    # A broken evaluator-owned oracle is an infrastructure error, never an agent
    # failure. Validate it outside the untrusted-output error handler.
    if task.outputs:
        expected = dict(solution.artifacts)
        if (solution.answer is not None or set(expected) != set(task.outputs)
                or len(expected) != len(solution.artifacts)):
            raise ValueError("Invalid evaluator-owned solution")
        expected_values = {path:strict_json(text) for path,text in expected.items()}
    else:
        if solution.artifacts or solution.answer is None:
            raise ValueError("Invalid evaluator-owned solution")
        expected_answer = strict_json(solution.answer)
    if type(finished) is not bool or not finished:
        return Grade(False, "not_finished")
    if not isinstance(files, dict):
        return Grade(False, "invalid_state")
    try:
        for path, content in files.items():
            safe_path(path)
            if not isinstance(content, str) or len(content) > 4096:
                return Grade(False, "invalid_state")
        if set(files) != set(task.files) | set(task.outputs):
            return Grade(False, "file_set_mismatch")
        if any(files.get(path) != text for path, text in task.inputs):
            return Grade(False, "input_modified")
        if task.outputs:
            for path in task.outputs:
                if not typed_equal(strict_json(files[path]), expected_values[path]):
                    return Grade(False, "wrong_output")
        else:
            if not typed_equal(strict_json(answer), expected_answer):
                return Grade(False, "wrong_output")
    except (ValueError, TypeError, RecursionError, UnicodeError):
        return Grade(False, "malformed_output")
    return Grade(True, "correct")
