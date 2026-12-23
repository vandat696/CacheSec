"""Load only the eight pinned teaching projects. No CLI, Docker or provider at import."""

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from app.projects.local_project_source import LocalProjectSource
from app.projects.project_catalog import CatalogProject, TaskDescriptor, load_project

ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / "research/protocols/developer-v1.json"
PROJECTS = ("parcel", "cinema", "library", "audio", "meter", "board", "garden", "bakery")
HOLDOUT = PROJECTS[-2:]


@dataclass(frozen=True)
class Case:
    project: CatalogProject
    task: TaskDescriptor
    binding: dict
    files: dict
    rules: dict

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


def load():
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
