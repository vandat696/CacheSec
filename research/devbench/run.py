"""Explicit, budgeted live execution. Without --live, only validate the benchmark."""

import argparse
import json
import subprocess
import time
from uuid import uuid4

from agenticache.storage.sqlite_action_experiences import SqliteActionExperienceStore
from app.agents.codex.app_server import uses_chatgpt_login
from app.agents.codex.cache_binding import DEFAULT_TOP_K, TOP_K_MODES, local_policy
from app.projects.local_project_source import LocalProjectSource
from research.analysis.paired_cache import MODEL, VERSION, FixtureHost, Trial
from research.devbench.controls import verify
from research.devbench.grading import grade
from research.devbench.suite import ROOT, load, phase, schedule_digest
from research.devbench.worker import DockerJudge


class DeveloperTrial(Trial):
    def __init__(self, case, store, top_k):
        self.outputs = {}
        self.case = case
        super().__init__(
            dict(
                token="bench-002-synthetic"
                if case.probes is not None
                else "developer-v1-synthetic",
                local_project=case.binding,
                source=LocalProjectSource(ROOT / "demo-projects"),
                cache_mode="compare",
                advice_top_k=top_k,
            ),
            host_factory=FixtureHost,
        )
        self.host.experience_store = store

    def emit(self, kind, data):
        super().emit(kind, data)
        if kind == "branch_start":
            self.origins = {"project": 0, "general": 0}
            self.preparation_ms = 0.0
            self.first_choices = self.matches = 0
            self.matched_ranks = [0] * 5
        elif kind == "model_request":
            self.preparation_ms += data["timings_ms"]["advice_ms"]
        elif kind == "action_advice" and data["http_status"] == 200:
            for item in data["recommendations"]:
                self.origins[item["origin"]] += 1
        elif kind == "advice_choice" and data["first_choice"]:
            self.first_choices += 1
            if (rank := data["suggestion_rank"]) is not None:
                self.matches += 1
                self.matched_ranks[rank - 1] += 1
        elif kind == "branch_summary":
            self.row[data["branch"]].update(
                preparation_ms=round(self.preparation_ms, 3),
                first_choices=self.first_choices,
                matches=self.matches,
                matched_ranks=self.matched_ranks,
                origins=self.origins,
            )

    def assess(self):
        # Defer both checks until after the timed model turns.
        self.outputs[self.phase] = (self.message, dict(self.host.tools.staged))
        return None

    def pair(self, row, execute):
        self.row = row
        self.run(self.case.task.prompt)
        for branch, output in self.outputs.items():
            started = time.monotonic()
            try:
                row[branch]["correct"] = grade(self.case, *output, execute)
            except subprocess.TimeoutExpired:
                # Retry a Docker client timeout once with the identical isolated draft.
                # A candidate timeout (TimeoutError) remains a failure.
                row[branch]["judge_retries"] = 1
                row[branch]["correct"] = grade(self.case, *output, execute)
            row[branch]["grade_ms"] = round(1000 * (time.monotonic() - started), 3)


def measure(plan, store, execute, output, budget, *, completed=0, top_k=DEFAULT_TOP_K):
    if not 0 <= completed < len(plan):
        raise ValueError("INVALID_PREFIX_LENGTH")
    used = 0
    for step, case in enumerate(plan[completed:], completed + 1):
        row = dict(
            step=step,
            **phase(case, step),
            project=case.binding["project_id"],
            task=case.task.task_id,
            kind=case.kind,
            manifest=case.binding["snapshot"]["manifest_digest"],
            model=MODEL,
            cli=VERSION,
            policy=local_policy(top_k),
            top_k=top_k,
            capacity=store.capacity,
        )
        try:
            trial = DeveloperTrial(case, store, top_k)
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
                row["sqlite_bytes"] = (
                    db.execute("PRAGMA page_count").fetchone()[0]
                    * db.execute("PRAGMA page_size").fetchone()[0]
                )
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
    mode.add_argument(
        "--list-prompts", action="store_true", help="Print prompts in execution order"
    )
    parser.add_argument("--top-k", choices=TOP_K_MODES, default=DEFAULT_TOP_K)
    parser.add_argument("--budget", type=int)
    parser.add_argument(
        "--variant", choices=["developer-v1", "symptoms-v1", "bench-002"], default="developer-v1"
    )
    args = parser.parse_args()
    if args.live and (not args.budget or args.budget < 1):
        parser.error("--live requires a positive --budget in tokens")
    plan = load(args.variant)
    if args.list_prompts:
        for step, case in enumerate(plan, 1):
            info = phase(case, step)
            label = f"{case.kind} {info.get('level', '')}".strip()
            print(f"{step:03} [{case.task.task_id}] {label} · {case.task.prompt}")
        return
    print(args.variant, len(plan), "tasks validated", "top-k", args.top_k)
    if not args.live and not args.check_judge:
        return
    try:
        execute = DockerJudge(python_only=args.variant == "bench-002")
    except (OSError, subprocess.SubprocessError):
        parser.exit(
            2,
            "Check Docker and local images (Python 3.12 slim, plus Node 24 slim for V1). "
            "No model called.\n",
        )
    verify(plan, execute)
    print("Judge controls passed for", len(plan), "tasks", flush=True)
    if not args.live:
        return
    if not uses_chatgpt_login():
        raise RuntimeError("CHATGPT_LOGIN_REQUIRED")
    prefix = "bench-002-" if args.variant == "bench-002" else "developer-"
    root = ROOT / "research/results" / (prefix + uuid4().hex)
    root.mkdir(parents=True)
    print(root, flush=True)
    metadata = dict(
        benchmark=args.variant,
        policy=local_policy(args.top_k),
        top_k=args.top_k,
        model=MODEL,
        cli=VERSION,
        effort="medium",
        schedule_sha256=schedule_digest(plan, args.variant),
        judge=execute.images,
        budget=args.budget,
        initial_entries=0,
        order=["off", "verified"],
        capacity=100,
    )
    (root / "run.json").write_text(json.dumps(metadata, indent=2), encoding="utf8")
    with (root / "pairs.jsonl").open("x", encoding="utf8") as out:
        measure(
            plan,
            SqliteActionExperienceStore(root / "dev.sqlite3"),
            execute,
            out,
            args.budget,
            top_k=args.top_k,
        )


if __name__ == "__main__":
    main()
