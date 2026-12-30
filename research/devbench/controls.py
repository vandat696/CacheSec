"""Build reviewable positive and negative controls without accessing a model."""

import ast
import json
import subprocess

from research.devbench.grading import grade, python_outputs, replace_function, same


def reference(case):
    task = case.task
    rule = case.rules[task.task_id]
    kind = case.kind
    file = task.editable_paths[0]
    if kind == "locate":
        return rule["answer"], {}
    if kind == "trace":
        return json.dumps(rule["answer"]), {}
    if case.probes is not None:
        return python_reference(case, rule)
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


def python_reference(case, rule):
    if case.kind == "regression":
        test = case.probes[rule["target"]]
        for args, before, after in zip(test["args"], test["before"], test["after"], strict=True):
            if not same(before, after):
                return "", {
                    "tests/example.json": json.dumps(dict(args=args, expected=after)).encode()
                }
        raise ValueError("NO_COUNTEREXAMPLE")
    patch = {}
    for key in rule["targets"]:
        module, name = key.split(".")
        path = module + ".py"
        source = case.files[path].decode()
        (node,) = [
            n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == name
        ]
        old = ast.get_source_segment(source, node)
        patch[path] = source.replace(old, case.probes[key]["solution"], 1).encode()
    return "", patch


def verify(plan, judge):
    def execute(lang, payload):
        try:
            return judge(lang, payload)
        except subprocess.TimeoutExpired:
            print("Retrying Docker client timeout for", case.task.task_id, flush=True)
            return judge(lang, payload)

    verified = {}
    for case in plan:
        if case.probes is not None and case.project.root not in verified:
            print("Checking", case.project.root.name, flush=True)
            expected = {key: test["before"] for key, test in case.probes.items()}
            actual = python_outputs(case, {}, execute)
            if not same(actual, expected):
                raise ValueError("BASELINE_MISMATCH " + case.project.root.name)
            verified[case.project.root] = actual
        message, staged = reference(case)
        if not grade(case, message, staged, execute):
            raise ValueError("REFERENCE_FAILED " + case.task.task_id)
        before = {path: case.files[path] for path in staged}
        if case.probes is not None and case.kind == "workflow":
            for path in staged:
                if grade(case, "", {**staged, path: before[path]}, execute):
                    raise ValueError("PARTIAL_FIX_PASSED " + case.task.task_id)

        # For Python, the unmodified snapshot was executed once for the whole project.
        def unchanged(lang, payload):
            if case.probes is None:
                return execute(lang, payload)
            return verified[case.project.root]

        if grade(case, "", before, unchanged):
            raise ValueError("UNCHANGED_PASSED " + case.task.task_id)
        if grade(case, message, {**staged, "unrelated.txt": b"x"}, execute):
            raise ValueError("SCOPE_FAILED " + case.task.task_id)
