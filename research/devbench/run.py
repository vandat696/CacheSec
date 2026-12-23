"""Explicit, budgeted live execution. Without --live, only validate the benchmark."""

import argparse
import hashlib
import json
import subprocess
import tempfile
import time
from pathlib import Path
from uuid import uuid4

from agenticache.storage.sqlite_action_experiences import SqliteActionExperienceStore
from app.agents.codex.app_server import uses_chatgpt_login
from app.agents.codex.cache_binding import POLICY
from app.projects.local_project_source import LocalProjectSource
from research.analysis.paired_cache import MODEL, VERSION, FixtureHost, Trial
from research.devbench.controls import verify
from research.devbench.grading import grade
from research.devbench.suite import LOCK, ROOT, load
from research.devbench.worker import DockerJudge


class DeveloperTrial(Trial):
    def __init__(self, case, store):
        self.outputs = {}
        self.case = case
        super().__init__(
            dict(
                token="developer-v1-synthetic",
                local_project=case.binding,
                source=LocalProjectSource(ROOT / "demo-projects"),
                cache_mode="compare",
            ),
            host_factory=FixtureHost,
        )
        self.host.experience_store = store

    def assess(self):
        # Defer both checks until after the timed model turns.
        self.outputs[self.phase] = (self.message, dict(self.host.tools.staged))
        return None

    def pair(self, row, execute):
        self.row = row
        self.run(self.case.task.prompt)
        for branch, output in self.outputs.items():
            started = time.monotonic()
            row[branch]["correct"] = grade(self.case, *output, execute)
            row[branch]["grade_ms"] = round(1000 * (time.monotonic() - started), 3)


def measure(plan, store, execute, output, budget):
    used = 0
    for step, case in enumerate(plan, 1):
        row = dict(
            step=step,
            block=(step - 1) // 20 + 1,
            project=case.binding["project_id"],
            task=case.task.task_id,
            kind=case.kind,
            holdout=step > 80,
            manifest=case.binding["snapshot"]["manifest_digest"],
            model=MODEL,
            cli=VERSION,
            policy=POLICY + "-prefix-v1",
            capacity=store.capacity,
        )
        try:
            trial = DeveloperTrial(case, store)
            try:
                trial.pair(row, execute)
            finally:
                trial.close()
            if not row.get("matched") or row.get("status") != "completed":
                raise RuntimeError("INCOMPLETE_PAIR")
            for branch in ("off", "verified"):
                sample = row[branch]
                if type(sample["correct"]) is not bool or any(
                    type(sample[k]) is not int or sample[k] < 0 for k in ("input", "output")
                ):
                    raise RuntimeError("MISSING_MEASUREMENT")
                used += sample["input"] + sample["output"]
            if row["off"]["advised"] or row["off"]["learned"]:
                raise RuntimeError("CONTROL_CONTAMINATION")
            with store.connection() as db:
                row["entries"] = db.execute(
                    "SELECT count(*) FROM action_experiences_v3"
                ).fetchone()[0]
        except Exception as error:
            row["failure"] = (
                str(error)
                if isinstance(error, RuntimeError)
                and str(error)
                in {
                    "INCOMPLETE_PAIR",
                    "MISSING_MEASUREMENT",
                    "CONTROL_CONTAMINATION",
                    "JUDGE_UNAVAILABLE",
                }
                else type(error).__name__
            )
            raise
        finally:
            print(json.dumps(row), file=output, flush=True)
        print(step, row["task"], "tokens", used, flush=True)
        if used >= budget and step < len(plan):
            raise RuntimeError("SOFT_BUDGET_REACHED")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--check-judge", action="store_true")
    parser.add_argument("--budget", type=int)
    args = parser.parse_args()
    if args.live and (not args.budget or args.budget < 1):
        parser.error("--live requires a positive --budget in tokens")
    plan = load()
    print(len(plan), "tasks validated")
    if not args.live and not args.check_judge:
        return
    try:
        execute = DockerJudge()
    except (OSError, subprocess.SubprocessError):
        parser.exit(
            2,
            "Check Docker and images python:3.12-slim and node:24-slim. No model called.\n",
        )
    verify(plan, execute)
    if not args.live:
        return
    if not uses_chatgpt_login():
        raise RuntimeError("CHATGPT_LOGIN_REQUIRED")
    root = ROOT / "research/results" / ("developer-" + uuid4().hex)
    root.mkdir(parents=True)
    print(root, flush=True)
    metadata = dict(
        benchmark="developer-v1",
        policy=POLICY + "-prefix-v1",
        model=MODEL,
        cli=VERSION,
        effort="medium",
        schedule_sha256=hashlib.sha256(LOCK.read_bytes()).hexdigest(),
        judge=execute.images,
        budget=args.budget,
        initial_entries=0,
        order=["off", "verified"],
        capacity=100,
    )
    (root / "run.json").write_text(json.dumps(metadata, indent=2), encoding="utf8")
    with (
        tempfile.TemporaryDirectory() as tmp,
        (root / "pairs.jsonl").open("x", encoding="utf8") as out,
    ):
        measure(
            plan, SqliteActionExperienceStore(Path(tmp) / "dev.sqlite3"), execute, out, args.budget
        )


if __name__ == "__main__":
    main()
