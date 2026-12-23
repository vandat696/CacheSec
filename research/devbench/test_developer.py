"""Offline contract checks. Never run untrusted model code or contact a provider."""

import hashlib
import io
import json
import threading
from collections import Counter
from types import SimpleNamespace

import pytest

from research.devbench import run, suite
from research.devbench.controls import reference
from research.devbench.grading import grade, same
from research.devbench.report import render
from research.devbench.worker import DockerJudge


@pytest.fixture(scope="module")
def plan():
    return suite.load()


def test_schedule_has_distinct_tasks_and_separate_unseen_projects(plan):
    assert len(set(c.task.prompt for c in plan)) == len(plan) == 100
    first = {c.binding["project_id"] for c in plan[:80]}
    last = {c.binding["project_id"] for c in plan[80:]}
    assert len(first) == 6 and len(last) == 2 and first.isdisjoint(last)
    assert len({c.binding["snapshot"]["source_profile_digest"] for c in plan}) == 8
    assert Counter(c.kind for c in plan) == dict(
        bug=24, feature=24, change=16, locate=8, trace=6, sql=8, regression=6, sync=2, config=6
    )
    for c in plan:
        assert "checks.json" not in c.files and "project.json" not in c.files
        assert not any(k.startswith("tasks/") for k in c.files)
        message, patch = reference(c)
        assert not grade(c, message, {**patch, "extra": b"x"}, None)
        assert not grade(c, "", {}, None)
        if c.kind not in ("feature", "bug", "change", "sql"):
            assert grade(c, message, patch, None)
        if c.kind in ("feature", "bug", "change"):
            rule = c.rules[c.task.task_id]
            assert not same(rule["baseline"], [x[1] for x in rule["cases"]])


def test_source_or_oracle_change_blocks_measurement(monkeypatch):
    projects, cases = suite.catalog()
    projects["dev-board"]["snapshot"] = "changed"
    monkeypatch.setattr(suite, "catalog", lambda: (projects, cases))
    with pytest.raises(ValueError, match="SNAPSHOT_CHANGED"):
        suite.load()


def test_grading_checks_siblings_and_accepts_alternative_implementations(plan):
    c = next(c for c in plan if c.task.task_id == "parcel-boxes")
    observed = []

    def results(lang, payload):
        assert lang == "py" and "solution" not in payload
        for rule in c.rules.values():
            if "cases" not in rule:
                continue
            for i, (args, answer) in enumerate(rule["cases"]):
                if [rule["function"], args] in payload["calls"]:
                    observed.append(answer if rule["function"] == "boxes" else rule["baseline"][i])
        return observed

    _, patch = reference(c)
    path = c.task.editable_paths[0]
    patch[path] += b"\n# Equivalent implementation\n"
    assert grade(c, "", patch, results)
    assert len(observed) > len(c.rules[c.task.task_id]["cases"])
    assert not grade(c, "", patch, lambda *_: observed[:-1] + ["changed"])
    assert not same(True, 1)


def test_isolation_and_failure_handling(monkeypatch):
    def fake(args, **kw):
        assert "--network=none" in args and "--read-only" in args
        assert "--pull=never" in args and "--user=65534:65534" in args
        assert "secret text" not in str(args)
        return SimpleNamespace(returncode=125)

    monkeypatch.setattr("subprocess.check_output", lambda *a, **k: "sha256:local")
    monkeypatch.setattr("subprocess.run", fake)
    with pytest.raises(RuntimeError, match="JUDGE_UNAVAILABLE"):
        DockerJudge()("py", dict(code="secret text"))


class OfflineHost:
    """Use the real pair coordinator, scripted replies, no CLI or credentials."""

    def __init__(self, setup, *, emit, experiment_stop):
        self.setup, self.emit = setup, emit
        self.cancelled = threading.Event()
        self.model = run.MODEL
        self.calls = set()
        self.shadow = None
        self.tools = self.create_tools()
        self.gateway = SimpleNamespace(
            namespace="mock",
            reset_observations=lambda: None,
            summary=lambda: dict(initial_request_digest="same", model_requests=1),
        )

    def create_tools(self):
        return SimpleNamespace(
            snapshot_id="mock", snapshot=self.setup["local_project"]["snapshot"], staged={}
        )

    def cache_namespace(self):
        return "mock"

    def start_thread(self):
        pass

    def command(self, cmd):
        self.emit(
            "usage", {"total": {"inputTokens": 10, "outputTokens": 3, "cachedInputTokens": 0}}
        )
        self.emit("message", {"text": "ungraded example"})
        self.emit("turn", {"status": "completed"})

    def close(self):
        pass


def test_full_dry_run_through_pair_coordinator(plan, monkeypatch, tmp_path):
    monkeypatch.setattr(run, "FixtureHost", OfflineHost)
    out = io.StringIO()
    store = run.SqliteActionExperienceStore(tmp_path / "test.sqlite")
    run.measure(plan, store, None, out, 2600)
    rows = [json.loads(s) for s in out.getvalue().splitlines()]
    assert len(rows) == 100 and all(r["matched"] for r in rows)
    assert all(r["verified"]["correct"] is False for r in rows)
    assert "ungraded example" not in out.getvalue()
    metadata = dict(
        schedule_sha256=hashlib.sha256(suite.LOCK.read_bytes()).hexdigest(),
        model=run.MODEL,
        cli=run.VERSION,
        capacity=100,
        initial_entries=0,
        order=["off", "verified"],
        policy=rows[0]["policy"],
        benchmark="developer-v1",
    )
    assert "1300 / 1300" in render(metadata, rows, plan)
    rows[0]["off"]["correct"] = rows[1]["verified"]["correct"] = True
    rows[2]["off"]["correct"] = rows[2]["verified"]["correct"] = True
    assert "Cùng đạt 1 · Chỉ tắt đạt 1 · Chỉ bật đạt 1 · Cùng sai 97" in render(
        metadata, rows, plan
    )
    assert "Chưa đủ" in render(metadata, rows[:-1], plan)
    with pytest.raises(ValueError, match="RUN_MISMATCH"):
        render(metadata, rows[::-1], plan)
    rows[0]["off"]["advised"] = 1
    with pytest.raises(ValueError, match="INVALID_BRANCH"):
        render(metadata, rows, plan)
    with pytest.raises(RuntimeError, match="SOFT_BUDGET"):
        run.measure(plan, store, None, io.StringIO(), 10)
