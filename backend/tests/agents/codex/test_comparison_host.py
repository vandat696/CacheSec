"""Coordinator failure boundaries: fresh tool state, no steering, no stale pair."""

import threading
from types import SimpleNamespace

import pytest

from app.agents.codex import comparison_host
from app.agents.codex.control_tools import ToolFailure


def fixture_comparison(monkeypatch, *, outcome="completed", change_after_off=False):
    events, phases, tool_states = [], [], []
    binding = {"version": "source-a"}

    class Tools:
        def __init__(self, *args):
            self.tool_lock = threading.Lock()
            self.snapshot_id = "snapshot-a"
            self.snapshot = {"manifest_digest": binding["version"]}
            tool_states.append(self)

    class Host:
        def __init__(self, setup, *, emit, experiment_stop):
            self.emit = emit
            self.cancelled = threading.Event()
            self.tools = Tools()
            self.model, self.turn = "same-model", None
            self.calls = set()
            self.shadow = SimpleNamespace(invalidate=lambda *_: None)
            self.gateway = SimpleNamespace(
                namespace="source-a",
                lock=threading.Lock(),
                reset_observations=lambda: None,
                summary=lambda: {
                    "initial_request_digest": "same-request",
                    "model_requests": 1,
                    "inference_bypassed": 0,
                    "admitted": 0,
                },
            )

        def cache_namespace(self):
            return self.tools.snapshot["manifest_digest"]

        def start_thread(self):
            pass

        def create_tools(self):
            return Tools()

        def command(self, value):
            if value["action"] == "stop":
                self.cancelled.set()
                return
            phases.append(self.gateway.mode)
            self.emit("turn", {"status": outcome})

        def close(self):
            pass

    monkeypatch.setattr(comparison_host, "CodexHost", Host)

    def record(_self, kind, data):
        events.append((kind, data))
        if change_after_off and kind == "branch_summary" and data["branch"] == "off":
            binding["version"] = "source-b"

    monkeypatch.setattr(comparison_host.CodexComparisonHost, "emit", record)
    instance = comparison_host.CodexComparisonHost(
        {
            "token": "fixture-token",
            "snapshot_id": "snapshot-a",
            "cache_mode": "compare",
        }
    )
    return instance, events, phases, tool_states


def test_pair_recreates_tool_state_and_keeps_same_prompt_context(monkeypatch):
    instance, events, phases, tools = fixture_comparison(monkeypatch)
    instance.run("one common prompt")
    assert phases == ["off", "verified"]
    assert len(tools) == 3 and len({id(tool) for tool in tools}) == 3
    summary = next(data for kind, data in events if kind == "comparison_summary")
    assert summary["initial_conditions_match"] is True
    assert summary["order_controlled"] is False
    assert all(
        branch["usage"] is None and branch["test_status"] is None for branch in summary["branches"]
    )


def test_changed_binding_stops_before_the_cache_branch(monkeypatch):
    instance, events, phases, _ = fixture_comparison(monkeypatch, change_after_off=True)
    instance.run("one common prompt")
    assert phases == ["off"]
    assert ("error", {"code": "COMPARISON_BINDING_CHANGED"}) in events
    summary = next(data for kind, data in events if kind == "comparison_summary")
    assert summary["status"] == "failed" and summary["initial_conditions_match"] is None


def test_failed_phase_is_retained_and_does_not_start_the_next_branch(monkeypatch):
    instance, events, phases, _ = fixture_comparison(monkeypatch, outcome="failed")
    instance.run("prompt")
    assert phases == ["off"]
    assert next(data for kind, data in events if kind == "comparison_summary")["status"] == "failed"


def test_steering_and_new_runs_wait_for_previous_turn_and_tool(monkeypatch):
    instance, _, _, _ = fixture_comparison(monkeypatch)
    instance.active = SimpleNamespace(is_alive=lambda: True)
    with pytest.raises(ToolFailure, match="COMPARISON_RUNNING"):
        instance.command({"action": "send", "prompt": "different intervention"})
    instance.active = None
    instance.host.turn = "still-stopping"
    with pytest.raises(ToolFailure, match="PREVIOUS_TURN_STOPPING"):
        instance.command({"action": "send", "prompt": "new task"})
    instance.host.turn = None
    with instance.host.gateway.lock:
        with pytest.raises(ToolFailure, match="PREVIOUS_MODEL_REQUEST_STOPPING"):
            instance.command({"action": "send", "prompt": "new task"})
    with instance.host.tools.tool_lock:
        with pytest.raises(ToolFailure, match="PREVIOUS_TOOL_STOPPING"):
            instance.command({"action": "send", "prompt": "new task"})
