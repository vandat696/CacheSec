"""Grade isolated drafts by behavior and file scope. No candidate code runs on this host."""

import json
import re


def same(a, b):
    if isinstance(b, list):
        return (
            isinstance(a, list)
            and len(a) == len(b)
            and all(same(x, y) for x, y in zip(a, b, strict=True))
        )
    if isinstance(b, dict):
        return (
            isinstance(a, dict)
            and a.keys() == b.keys()
            and all(same(a[k], v) for k, v in b.items())
        )
    if type(b) in (float, int):
        return type(a) in (float, int) and a == b
    return type(a) is type(b) and a == b


def replace_function(source, rule):
    """Construct a positive control from a reviewed solution outside the agent's source."""
    name = rule["function"]
    body = rf"^(?:def {name}\(.*\):\n    return .*|function {name}\(.*\) \{{\n  return .*\n\}})$"
    result, count = re.subn(body, lambda _: rule["solution"], source, flags=re.M)
    if count != 1:
        raise ValueError("REFERENCE_FUNCTION_NOT_FOUND")
    return result


def grade(case, message, staged, execute):
    task = case.task
    rule = case.rules[task.task_id]
    kind = rule["kind"]
    paths = task.editable_paths
    if case.probes is not None and kind not in ("trace", "locate"):
        return grade_python(case, rule, staged, execute)
    if kind in ("trace", "locate"):
        if staged:
            return False
        if kind == "locate":
            return message.strip() == rule["answer"]
        try:
            return same(json.loads(message), rule["answer"])
        except (ValueError, RecursionError):
            return False
    if set(staged) != set(paths):
        return False
    try:
        code = staged[paths[0]].decode("utf-8-sig")
        if kind in ("config", "sync"):
            if not same(json.loads(code), rule["value"]):
                return False
            if kind == "sync":
                before = case.files["README.md"].decode().splitlines()
                after = staged["README.md"].decode("utf-8-sig").splitlines()
                return after == [
                    s.replace("20.", str(rule["value"]["sample_limit"]) + ".") for s in before
                ]
            return True
        if kind == "regression":
            candidate = json.loads(code)
            target = case.rules[rule["target"]]
            for (args, expected), baseline in zip(target["cases"], target["baseline"], strict=True):
                if not same(expected, baseline) and same(
                    candidate, {target["function"]: [dict(args=args, expected=expected)]}
                ):
                    return True
            return False
    except (ValueError, RecursionError):
        return False
    if kind == "sql":
        schema = case.files["db/schema.sql"].decode()
        payload = dict(schema=schema, table=schema.split()[2], fixtures=rule["fixtures"], code=code)
        return same(execute("sql", payload), rule["answer"])
    if kind not in ("bug", "feature", "change"):
        raise ValueError("UNKNOWN_CHECK")
    calls, answers = [], []
    for sibling in case.project.tasks:
        item = case.rules[sibling.task_id]
        if sibling.editable_paths != paths or "cases" not in item:
            continue
        for i, (args, result) in enumerate(item["cases"]):
            calls.append([item["function"], args])
            answers.append(result if task.task_id == sibling.task_id else item["baseline"][i])
    return same(execute(paths[0].split(".")[-1], dict(code=code, calls=calls)), answers)


def python_outputs(case, staged, execute):
    try:
        modules = {
            path[:-3]: staged.get(path, source).decode("utf-8-sig")
            for path, source in case.files.items()
            if path.endswith(".py")
        }
    except UnicodeDecodeError:
        return None
    calls = {key: test["args"] for key, test in case.probes.items()}
    return execute("modules", dict(modules=modules, calls=calls))


def grade_python(case, rule, staged, execute):
    if set(staged) != set(case.task.editable_paths):
        return False
    if case.kind == "regression":
        try:
            value = json.loads(staged["tests/example.json"].decode("utf-8-sig"))
        except (ValueError, RecursionError):
            return False
        test = case.probes[rule["target"]]
        return any(
            not same(before, after) and same(value, dict(args=args, expected=after))
            for args, before, after in zip(test["args"], test["before"], test["after"], strict=True)
        )
    expected = {
        key: test["after" if key in rule["targets"] else "before"]
        for key, test in case.probes.items()
    }
    expected.update(rule.get("integration", {}))
    return same(python_outputs(case, staged, execute), expected)
