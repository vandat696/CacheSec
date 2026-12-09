"""Bypass, real tool outcomes, dependencies and durable candidates remain distinct."""

import json
from dataclasses import replace

import pytest
from cachesec.contracts import ActionKey, ToolAction
from cachesec.storage.memory_action_decisions import MemoryActionDecisionStore
from cachesec.storage.sqlite_action_decisions import SqliteActionDecisionStore

from app.agents.codex.model_gateway import ModelGateway
from app.agents.codex.responses_wire import (
    action_response,
    canonical,
    completed_response,
    response_sse,
)


def gateway(store=None, *, dependencies=lambda: "source-a", check=lambda: None):
    calls, events = [], []
    action = ToolAction("read_file", '{"path":"a.py"}')

    def model(body, headers):
        calls.append(json.loads(body))
        return 200, response_sse(action_response(action)), None

    instance = ModelGateway(
        mode="verified",
        cache=store or MemoryActionDecisionStore(),
        namespace="scope-a",
        check=check,
        dependency_digest=dependencies,
        permitted=frozenset({"a.py"}),
        upstream=model,
        emit=lambda *event: events.append(event),
    )
    return instance, calls, events


def request(instance):
    value = {
        "model": "fixture",
        "stream": True,
        "input": [{"role": "user", "content": "Read a.py"}],
    }
    _, body, _ = instance.resolve(value, canonical(value).encode(), {})
    call_id = completed_response(body)["output"][0]["call_id"]
    source = instance.decision_source(call_id, "read_file", {"path": "a.py"})
    return call_id, source


def complete(instance, call_id, success=True):
    instance.tool_completed("read_file", {"path": "a.py"}, success, call_id=call_id, duration_ms=7)


def test_bypass_is_not_a_successful_tool_and_trace_links_the_decision():
    instance, calls, events = gateway()
    try:
        first, _ = request(instance)
        complete(instance, first)
        cached, source = request(instance)
        assert source == "cache" and len(calls) == 1
        assert instance.summary()["inference_bypassed"] == 1
        assert instance.summary()["cached_tools_succeeded"] == 0
        complete(instance, cached, False)
        complete(instance, cached, True)  # A duplicate completion cannot change accounting.
        summary = instance.summary()
        assert summary["cached_tools_succeeded"] == 0 and summary["cached_tools_failed"] == 1
        assert summary["cache_reasons"] == {"no_exact_entry": 1, "exact_verified": 1}
        outcome = next(
            data
            for kind, data in events
            if kind == "decision_tool_result" and data["call_id"] == cached
        )
        lookup = next(
            data for kind, data in events if kind == "model_request" and data["source"] == "cache"
        )
        assert outcome["decision_id"] == lookup["decision_id"] and outcome["success"] is False
        first_lookup = next(data for kind, data in events if kind == "model_request")
        assert lookup["entry_evidence_id"] == first_lookup["decision_id"]
        assert summary["timings_ms"]["tool_ms"] == 14
    finally:
        instance.close()


def test_state_changed_before_use_rejects_candidate_without_model_fallback():
    state = ["source-a"]
    instance, calls, events = gateway(dependencies=lambda: state[0])
    try:
        first, _ = request(instance)
        complete(instance, first)
        state[0] = "source-b"
        with pytest.raises(ValueError, match="CACHE_DEPENDENCIES_CHANGED"):
            request(instance)
        assert len(calls) == 1
        assert events[-1][1]["cache_reason"] == "dependencies_changed"
        assert events[-1][1]["model_dispatched"] is False
    finally:
        instance.close()


def test_authority_lost_after_bypass_is_recorded_as_failed_execution():
    allowed = [True]

    def check():
        if not allowed[0]:
            raise ValueError("AGENT_DENIED")

    instance, _, _ = gateway(check=check)
    try:
        first, _ = request(instance)
        complete(instance, first)
        cached, _ = request(instance)
        allowed[0] = False
        with pytest.raises(ValueError, match="AGENT_DENIED"):
            complete(instance, cached)
        assert instance.summary()["cached_tools_succeeded"] == 0
        assert instance.summary()["cached_tools_failed"] == 1
    finally:
        instance.close()


def test_store_reopened_in_another_gateway_reuses_only_current_dependencies(tmp_path):
    path = tmp_path / "cache.sqlite3"
    first, _, _ = gateway(SqliteActionDecisionStore(path))
    try:
        call, _ = request(first)
        complete(first, call)
    finally:
        first.close()
    second, calls, _ = gateway(SqliteActionDecisionStore(path))
    try:
        call, source = request(second)
        complete(second, call)
        assert source == "cache" and calls == []
        assert second.summary()["cache_entries_at_start"] == 1
        assert second.summary()["cached_tools_succeeded"] == 1
    finally:
        second.close()


def test_rejected_future_entry_does_not_count_as_bypass():
    instance, calls, _ = gateway()
    try:
        call, _ = request(instance)
        complete(instance, call)
        key = ActionKey(instance.namespace, instance.initial_request_digest)
        old = instance.cache.store.get(key)
        instance.cache.store.put(key, replace(old, created_at=old.created_at + 100))
        with pytest.raises(ValueError, match="CACHE_ACTION_REJECTED"):
            request(instance)
        assert instance.hits == 0 and len(calls) == 1
    finally:
        instance.close()
