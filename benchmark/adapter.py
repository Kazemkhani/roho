"""Bind reviewed task/solution pairs to the existing virtual agent runner.

Evaluator objects are not serialized into model messages. This is a Python-object
boundary, NOT the evaluator-owned process required for the future main study.
"""
from dataclasses import dataclass
from .contracts import Task, Solution, grade


@dataclass(frozen=True)
class BoundTask:
    task: Task
    solution: Solution

    @property
    def task_id(self):
        return self.task.task_id

    @property
    def family(self):
        return self.task.family

    @property
    def template_group(self):
        return self.task.group_id

    @property
    def prompt(self):
        return self.task.prompt

    @property
    def files(self):
        return self.task.files

    @property
    def output_paths(self):
        return self.task.outputs

    def grade(self, answer, files):
        # roho.agent invokes this only after its own finished/time-limit checks.
        return grade(self.task,self.solution,answer,files,finished=True).success
