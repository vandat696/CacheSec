"""Build reviewable positive and negative controls without accessing a model."""

import json

from research.devbench.grading import grade, replace_function, same


def reference(case):
    task = case.task
    rule = case.rules[task.task_id]
    kind = case.kind
    file = task.editable_paths[0]
    if kind == "locate":
        return rule["answer"], {}
    if kind == "trace":
        return json.dumps(rule["answer"]), {}
    if kind == "sql":
        return "", {file: rule["solution"].encode()}
    if kind in ("config", "sync"):
        staged = {file: json.dumps(rule["value"]).encode()}
        if kind == "sync":
            staged["README.md"] = case.files["README.md"].replace(
                b"20.", str(rule["value"]["sample_limit"]).encode() + b"."
            )
        return "", staged
    if kind == "regression":
        target = case.rules[rule["target"]]
        for (args, want), actual in zip(target["cases"], target["baseline"], strict=True):
            if not same(want, actual):
                payload = {target["function"]: [dict(args=args, expected=want)]}
                return "", {file: json.dumps(payload).encode()}
        raise ValueError("MISSING_COUNTEREXAMPLE")
    return "", {file: replace_function(case.files[file].decode(), rule).encode()}


def verify(plan, execute):
    for case in plan:
        message, staged = reference(case)
        if not grade(case, message, staged, execute):
            raise ValueError("REFERENCE_FAILED " + case.task.task_id)
        before = {path: case.files[path] for path in staged}
        if grade(case, "", before, execute):
            raise ValueError("UNCHANGED_PASSED " + case.task.task_id)
        if grade(case, message, {**staged, "unrelated.txt": b"x"}, execute):
            raise ValueError("SCOPE_FAILED " + case.task.task_id)
