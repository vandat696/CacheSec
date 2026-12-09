"""Persistent two-thread trajectories using physical files and a local model double."""

import threading
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.agents.codex import sequence_host
from app.agents.codex.control_tools import ToolFailure
from app.agents.codex.local_project_tools import LocalProjectTools
from app.projects.local_project_source import LocalProjectSource


def fixture_sequence(tmp_path, monkeypatch, *, outcome="completed"):
    root = tmp_path / "projects"
    (root / "empty").mkdir(parents=True)
    monkeypatch.setenv("CACHESEC_PROJECTS_ROOT", str(root))
    binding, _ = LocalProjectSource().capture("empty")
    events, calls, histories = [], [], {}

    def authority(self, path):
        return {"id": "authority"} if path == "/repository" else {"automation": {"can_start": True}}

    monkeypatch.setattr(LocalProjectTools, "request", authority)

    class Host:
        def __init__(self, setup, *, emit, experiment_stop, tools_factory):
            self.emit, self.cancelled = emit, threading.Event()
            self.tools = tools_factory(emit, self.cancelled)
            self.calls, self.turn, self.model = set(), None, "fixture-model"
            self.shadow = SimpleNamespace()
            self.gateway = SimpleNamespace(
                lock=threading.Lock(),
                reset_observations=lambda: None,
                summary=lambda: {
                    "initial_request_digest": self.gateway.initial_request_digest,
                    "model_requests": 2,
                    "inference_bypassed": 0,
                    "admitted": 0,
                },
            )
            self.start_thread()

        def start_thread(self):
            self.thread = str(uuid4())
            histories[self.thread] = []
            self.emit("ready", {"thread_id": self.thread})

        def command(self, command):
            if command["action"] == "stop":
                self.cancelled.set()
                return
            phase, history = self.gateway.mode, histories[self.thread]
            before = (
                self.tools.execute("read_file", {"path": "main.py"})["content"] if history else ""
            )
            calls.append(
                (
                    phase,
                    self.thread,
                    command["prompt"],
                    before,
                    self.gateway.expected_initial_digest,
                )
            )
            history.append(command["prompt"])
            self.gateway.initial_request_digest = "same" if len(history) == 1 else phase
            self.tools.execute(
                "write_file",
                {"path": "main.py", "content": before + phase + command["prompt"] + "\n"},
            )
            self.emit(
                "usage",
                {"total": {"inputTokens": len(history) * 100, "outputTokens": len(history) * 10}},
            )
            self.emit("turn", {"status": outcome})

        def close(self):
            self.cancelled.set()

    monkeypatch.setattr(sequence_host, "CodexHost", Host)
    monkeypatch.setattr(
        sequence_host.CodexSequenceHost,
        "emit",
        lambda self, kind, data: events.append((kind, data)),
    )
    instance = sequence_host.CodexSequenceHost(
        {
            "token": "fixture",
            "local_project": binding,
            "sequence_id": str(uuid4()),
            "owner": "owner",
            "cache_mode": "compare",
        }
    )
    return instance, events, calls, histories


def send(instance, prompt):
    instance.command({"action": "send", "prompt": prompt})
    instance.active.join(5)
    assert not instance.active.is_alive()


def test_two_prompts_reuse_two_threads_and_their_own_saved_files(tmp_path, monkeypatch):
    instance, events, calls, histories = fixture_sequence(tmp_path, monkeypatch)
    send(instance, "P1")
    send(instance, "P2")
    assert len(histories) == 2
    assert list(histories.values()) == [["P1", "P2"], ["P1", "P2"]]
    assert [c[0] for c in calls] == ["off", "verified", "off", "verified"]
    assert calls[0][1] == calls[2][1] != calls[1][1] == calls[3][1]
    assert calls[2][3] == "offP1\n" and calls[3][3] == "verifiedP1\n"
    assert [c[4] for c in calls] == [None, "same", None, None]
    summaries = [data for kind, data in events if kind == "comparison_summary"]
    assert [s["status"] for s in summaries] == ["completed", "completed"]
    assert [s["step_starting_states_match"] for s in summaries] == [True, False]
    assert [s["initial_conditions_match"] for s in summaries] == [True, False]
    assert all(s["sequence_initial_conditions_match"] for s in summaries)
    assert all(b["usage"]["inputTokens"] == 100 for s in summaries for b in s["branches"])
    assert all(s["step_duration_ms"] >= 0 for s in summaries)
    assert len([data for kind, data in events if kind == "workspace_saved"]) == 4
    assert instance.workspace.source.verify("empty", instance.workspace.baseline) == {}


def test_failed_branch_stops_series_but_preserves_saved_files(tmp_path, monkeypatch):
    instance, events, calls, _ = fixture_sequence(tmp_path, monkeypatch, outcome="failed")
    send(instance, "P1")
    assert len(calls) == 1 and instance.blocked
    assert (instance.workspace.root / "no-cache/main.py").read_text() == "offP1\n"
    assert next(data for kind, data in events if kind == "comparison_summary")["status"] == "failed"
    with pytest.raises(ToolFailure, match="SEQUENCE_TERMINATED"):
        instance.command({"action": "send", "prompt": "P2"})


def test_external_source_change_blocks_both_branches_before_dispatch(tmp_path, monkeypatch):
    instance, events, calls, _ = fixture_sequence(tmp_path, monkeypatch)
    send(instance, "P1")
    (instance.workspace.root / "cache/main.py").write_text("external")
    send(instance, "P2")
    assert len(calls) == 2 and instance.blocked
    assert [d for k, d in events if k == "comparison_summary"][-1]["status"] == "failed"


def test_quota_error_without_terminal_notification_finishes_and_preserves_files(
    tmp_path, monkeypatch
):
    instance, events, _, _ = fixture_sequence(tmp_path, monkeypatch)
    send(instance, "P1")
    before = {
        branch: (instance.workspace.root / branch / "main.py").read_bytes()
        for branch in ("no-cache", "cache")
    }
    commands = []

    def quota(command):
        commands.append(command)
        instance.host.gateway.initial_request_digest = "quota-request"
        instance.event("error", {"code": "CODEX_QUOTA_EXCEEDED"})
        # No turn/completed ever arrives: coordinator must not wait 620 seconds.

    instance.host.command = quota
    send(instance, "P2")
    assert len(commands) == 1
    assert instance.blocked
    summary = [data for kind, data in events if kind == "comparison_summary"][-1]
    assert summary["status"] == "failed"
    assert [branch["branch"] for branch in summary["branches"]] == ["off"]
    assert summary["branches"][0]["status"] == "failed"
    assert before == {
        branch: (instance.workspace.root / branch / "main.py").read_bytes()
        for branch in ("no-cache", "cache")
    }
    with pytest.raises(ToolFailure, match="SEQUENCE_TERMINATED"):
        instance.command({"action": "send", "prompt": "P3"})


def test_no_dispatch_while_previous_tool_is_stopping(tmp_path, monkeypatch):
    instance, _, calls, _ = fixture_sequence(tmp_path, monkeypatch)
    with instance.host.tools.tool_lock:
        with pytest.raises(ToolFailure, match="PREVIOUS_TOOL_STOPPING"):
            instance.command({"action": "send", "prompt": "P1"})
    assert not calls


def test_unknown_write_ack_terminates_sequence_even_if_model_reports_completion(
    tmp_path, monkeypatch
):
    instance, events, calls, _ = fixture_sequence(tmp_path, monkeypatch)
    original = instance.host.command

    def command(value):
        if value["action"] == "send":
            instance.event(
                "tool_end", {"success": False, "result": {"error": "PROJECT_WRITE_UNKNOWN"}}
            )
            instance.event("turn", {"status": "completed"})
        else:
            original(value)

    monkeypatch.setattr(instance.host, "command", command)
    send(instance, "P1")
    assert not calls and instance.blocked
    assert next(data for kind, data in events if kind == "comparison_summary")["status"] == "failed"


def test_model_guard_refreshes_namespace_and_new_paths_after_branch_write(tmp_path, monkeypatch):
    from app.agents.codex.host import CodexHost

    instance, _, _, _ = fixture_sequence(tmp_path, monkeypatch)
    instance.host.experiment_stop = instance.stop_event
    monkeypatch.setattr(
        instance.host,
        "cache_namespace",
        lambda: instance.host.tools.snapshot["manifest_digest"],
        raising=False,
    )
    CodexHost.check_model(instance.host)
    before = instance.host.gateway.namespace
    send(instance, "P1")
    CodexHost.check_model(instance.host)
    assert instance.host.gateway.namespace != before
    assert instance.host.gateway.permitted == frozenset({"main.py"})


def test_missing_cumulative_usage_does_not_invent_per_step_zero(tmp_path, monkeypatch):
    instance, _, _, _ = fixture_sequence(tmp_path, monkeypatch)
    instance.step = 1
    instance.usage = None
    assert instance.step_usage("off") is None
    instance.step = 2
    instance.usage = {"inputTokens": 100}
    assert instance.step_usage("off") is None
    instance.step = 3
    instance.usage = {"inputTokens": 125}
    assert instance.step_usage("off") == {"inputTokens": 25}
