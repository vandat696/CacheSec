"""Load pinned benchmark projects. No CLI, Docker or provider at import."""

import hashlib
import json
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path

from app.projects.local_project_source import LocalProjectSource
from app.projects.project_catalog import CatalogProject, TaskDescriptor, load_project

ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / "research/protocols/developer-v1.json"
PYTHON_LOCK = ROOT / "research/protocols/bench-002.json"
PROJECTS = ("parcel", "cinema", "library", "audio", "meter", "board", "garden", "bakery")
HOLDOUT = PROJECTS[-2:]


@dataclass(frozen=True)
class Case:
    project: CatalogProject
    task: TaskDescriptor
    binding: dict
    files: dict
    rules: dict
    probes: dict | None = None

    @property
    def kind(self):
        return self.rules[self.task.task_id]["kind"]


def fingerprint(project, files, raw_rules):
    digest = hashlib.sha256()
    parts = {**{"source/" + k: v for k, v in files.items()}, "checks.json": raw_rules}
    for name in ("project.json", *project.descriptor.tasks):
        parts[name] = (project.root / name).read_bytes()
    for name, content in sorted(parts.items()):
        digest.update(
            name.encode() + b"\0" + hashlib.sha256(content.replace(b"\r\n", b"\n")).digest()
        )
    return digest.hexdigest()


def catalog():
    projects = {}
    cases = {}
    source = LocalProjectSource(ROOT / "demo-projects")
    for index, slug in enumerate(PROJECTS):
        key = "dev-" + slug
        project = load_project(source.folder(key))
        if project.descriptor.project_id != key:
            raise ValueError("PROJECT_MISMATCH")
        binding, files = source.capture(key)
        raw = (project.root / "checks.json").read_bytes()
        rules = json.loads(raw)
        if set(rules) != {t.task_id for t in project.tasks}:
            raise ValueError("TASK_CHECK_MISMATCH")
        projects[key] = dict(
            snapshot=fingerprint(project, files, raw),
            runtime="js" if index % 2 else "py",
            holdout=slug in HOLDOUT,
        )
        for task in project.tasks:
            case = Case(project, task, binding, files, rules)
            if task.task_id in cases or task.test_profile_ref != "dev-v1-" + case.kind:
                raise ValueError("INVALID_TASK")
            cases[task.task_id] = case
    prompts = {" ".join(c.task.prompt.casefold().split()) for c in cases.values()}
    if len(prompts) != 100 or len(cases) != 100:
        raise ValueError("INVALID_TASK_SET")
    return projects, cases


def schedule_digest(plan, variant):
    if variant == "bench-002":
        return hashlib.sha256(PYTHON_LOCK.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    digest = hashlib.sha256(LOCK.read_bytes())
    if variant == "symptoms-v1":
        digest.update(json.dumps([c.task.prompt for c in plan]).encode())
    elif variant != "developer-v1":
        raise ValueError("UNKNOWN_VARIANT")
    return digest.hexdigest()


def with_symptoms(plan):
    prompts = {}
    for case in plan:
        if case.kind != "bug":
            continue
        key = case.binding["project_id"]
        if key not in prompts:
            data = json.loads((case.project.root / "symptoms.json").read_bytes())
            expected = {
                t.task_id for t in case.project.tasks if case.rules[t.task_id]["kind"] == "bug"
            }
            if set(data) != expected:
                raise ValueError("INVALID_SYMPTOM_SET")
            prompts[key] = data
    result = [
        replace(
            c,
            task=TaskDescriptor.model_validate(
                {**c.task.model_dump(), "prompt": prompts[c.binding["project_id"]][c.task.task_id]}
            ),
        )
        if c.kind == "bug"
        else c
        for c in plan
    ]
    if len({c.task.prompt for c in result}) != len(plan):
        raise ValueError("DUPLICATE_SYMPTOM")
    return result


def load_python():
    lock = json.loads(PYTHON_LOCK.read_bytes())
    source = LocalProjectSource(ROOT / "demo-projects")
    plan = []
    prompts = set()
    if lock["version"] != "bench-002" or len(lock["projects"]) != 5:
        raise ValueError("INVALID_PYTHON_SCHEDULE")
    for index, (key, spec) in enumerate(lock["projects"].items(), 1):
        project = load_project(source.folder(key))
        binding, files = source.capture(key)
        raw = (project.root / "checks.json").read_bytes()
        if (
            project.descriptor.project_id != key
            or not key.startswith(f"proj-{index:03}-")
            or fingerprint(project, files, raw) != spec["snapshot"]
        ):
            raise ValueError("BENCHMARK_SNAPSHOT_CHANGED")
        data = json.loads(raw)
        tasks = {t.task_id: t for t in project.tasks}
        if (
            len(tasks) != 30
            or len(spec["order"]) != 30
            or tasks.keys() != data["tasks"].keys()
            or set(spec["order"]) != tasks.keys()
        ):
            raise ValueError("INVALID_SCHEDULE")
        for uid in spec["order"]:
            task = tasks[uid]
            case = Case(project, task, binding, files, data["tasks"], data["probes"])
            rule = case.rules[uid]
            if (
                task.test_profile_ref != "bench-002-" + case.kind
                or rule["level"] not in ("unknown", "area", "symbol")
                or not uid.startswith(f"proj-{index:03}-task-")
            ):
                raise ValueError("INVALID_PYTHON_TASK")
            prompts.add(" ".join(task.prompt.casefold().split()))
            plan.append(case)
    if len(prompts) != len(plan):
        raise ValueError("DUPLICATE_PROMPT")
    return plan


def phase(case, step):
    if case.probes is not None:
        return {
            "block": (step - 1) // 30 + 1,
            "holdout": False,
            "level": case.rules[case.task.task_id]["level"],
        }
    return {"block": (step - 1) // 20 + 1, "holdout": step > 80}


def load(variant="developer-v1"):
    if variant == "bench-002":
        return load_python()
    lock = json.loads(LOCK.read_bytes())
    projects, cases = catalog()
    order = lock["order"]
    if lock["version"] != "developer-v1" or projects != lock["projects"]:
        raise ValueError("BENCHMARK_SNAPSHOT_CHANGED")
    if set(order) != set(cases) or len(order) != len(cases):
        raise ValueError("INVALID_SCHEDULE")
    result = [cases[key] for key in order]
    for i, case in enumerate(result):
        if projects[case.binding["project_id"]]["holdout"] != (i >= 80):
            raise ValueError("HOLDOUT_ORDER")
    if variant == "symptoms-v1":
        return with_symptoms(result)
    if variant != "developer-v1":
        raise ValueError("UNKNOWN_VARIANT")
    return result


if __name__ == "__main__":
    plan = load()
    print("developer-v1", len(plan), "unique prompts")
    for i in range(0, 100, 20):
        block = plan[i : i + 20]
        print(
            i + 1,
            i + 20,
            dict(Counter(c.kind for c in block)),
            dict(Counter(c.binding["project_id"] for c in block)),
        )
