"""Bounded catalog reuse across tasks never generalizes file edits or responses."""

import json
from dataclasses import replace

import pytest

from app.agents.codex.model_gateway import ModelGateway
from app.agents.codex.read_decisions import catalog_query
from app.agents.codex.responses_wire import (
    action_response,
    admission_result,
    canonical,
    completed_response,
    response_sse,
)
from cachesec.contracts import ToolAction
from cachesec.storage.memory_action_decisions import MemoryActionDecisionStore
from cachesec.storage.sqlite_action_decisions import SqliteActionDecisionStore


def value(prompt, **changes):
    return {
        "model": "fixture",
        "stream": True,
        "input": [{"role": "user", "content": prompt}],
        **changes,
    }


def request(gateway, prompt):
    body = value(prompt)
    return gateway.resolve(body, canonical(body).encode(), {})


@pytest.mark.parametrize("storage", ["memory", "sqlite"])
@pytest.mark.parametrize("wire", ["direct", "code"])
def test_catalog_learns_once_then_reuses_across_seven_tasks_and_source_changes(
    tmp_path, storage, wire
):
    calls, events, state = [], [], ["empty-source"]
    store = (
        MemoryActionDecisionStore()
        if storage == "memory"
        else SqliteActionDecisionStore(tmp_path / "decisions.sqlite3")
    )
    action = ToolAction("list_files", "{}")
    if wire == "code":
        action = ToolAction(
            "exec", canonical({"input": "const r = await tools.list_files({}); text(r);"})
        )

    def model(body, _headers):
        calls.append(json.loads(body))
        return 200, response_sse(action_response(action)), None

    gateway = ModelGateway(
        mode="verified",
        cache=store,
        namespace="owner-repo-policy",
        check=lambda: None,
        dependency_digest=lambda: state[0],
        permitted=frozenset(),
        upstream=model,
        emit=lambda *event: events.append(event),
    )
    try:
        for step in range(7):
            state[0] = f"source-after-step-{step}"
            gateway.begin_turn(catalog=True)
            _, payload, _ = request(gateway, f"different feature {step}")
            response = completed_response(payload)
            call_id = response["output"][0]["call_id"]
            source = gateway.decision_source(call_id, "list_files", {})
            assert source == ("model" if step == 0 else "cache")
            # This is the real host completion boundary, not a cached tool result.
            gateway.tool_completed("list_files", {}, True, call_id=call_id)
        assert len(calls) == 1
        assert gateway.summary()["inference_bypassed"] == 6
        assert gateway.summary()["cached_tools_succeeded"] == 6
        assert store.count(gateway.namespace) == 1
        assert any(data.get("cache_reason") == "scoped_verified" for _, data in events)
        saved = store.get(
            gateway.scoped_cache.key(
                gateway.namespace, catalog_query(value("ignored"), gateway.namespace)
            )
        )
        assert saved is not None and saved.schema_version == 2
        assert "different feature" not in str(saved)
        # A later inference within the turn is not a second discovery opportunity.
        request(gateway, "later decision")
        assert len(calls) == 2
    finally:
        gateway.close()


def test_catalog_context_keeps_model_tools_settings_and_privileged_instructions():
    original = value("first task")
    query = catalog_query(original, "scope")
    assert catalog_query(value("different task"), "scope") == query
    assert (
        catalog_query(
            {
                **original,
                "input": [{"role": "assistant", "content": "old history"}, *original["input"]],
            },
            "scope",
        )
        == query
    )
    for change in (
        {"model": "other"},
        {"tools": [{"name": "other"}]},
        {"reasoning": {"effort": "high"}},
        {"unknown_setting": "keep"},
        {"input": [{"role": "developer", "content": "different policy"}]},
    ):
        assert catalog_query({**original, **change}, "scope") != query


def test_catalog_cannot_admit_a_read_file_or_write_as_a_generalized_decision():
    action = ToolAction("write_file", '{"path":"app.py","content":"x"}')
    assert admission_result(action_response(action), frozenset())[1] == "non_read_tool"
    action = ToolAction(
        "exec",
        canonical({"input": 'const r = await tools.read_file({path:"app.py"}); text(r.content);'}),
    )
    assert admission_result(action_response(action), frozenset({"app.py"}))[1] == (
        "unsupported_tool_program"
    )
    assert (
        admission_result({"status": "completed", "output": [{"type": "message"}]}, frozenset())[1]
        == "final_or_narrative_response"
    )


def test_a_model_selected_file_read_does_not_generalize_to_a_different_prompt():
    from tests.agents.codex.test_model_gateway import PATH, fixture_gateway

    gateway, calls, _ = fixture_gateway()
    try:
        for prompt in ("add priority", "add statistics"):
            gateway.begin_turn(catalog=True)
            request(gateway, prompt)
            gateway.tool_completed("read_file", {"path": PATH}, True)
        assert len(calls) == 2 and gateway.hits == 0
        query = catalog_query(value("anything"), gateway.namespace)
        assert (
            gateway.scoped_cache.lookup(
                gateway.namespace,
                query,
                now=gateway.clock(),
                ttl_seconds=gateway.ttl_seconds,
            ).outcome
            == "miss"
        )
    finally:
        gateway.close()


@pytest.mark.parametrize(
    "replacement",
    [
        ToolAction("write_file", '{"path":"source/validation.py","content":"x"}'),
        ToolAction("read_file", '{"path":"source/validation.py"}'),
        ToolAction("search_source", '{"query":"TODO"}'),
    ],
)
def test_scoped_candidate_with_a_substituted_action_falls_back_to_model(replacement):
    from tests.agents.codex.test_model_gateway import fixture_gateway

    gateway, _, events = fixture_gateway()
    gateway.upstream = lambda *_: (
        200,
        response_sse(action_response(ToolAction("list_files", "{}"))),
        None,
    )
    try:
        gateway.begin_turn(catalog=True)
        request(gateway, "first")
        gateway.tool_completed("list_files", {}, True)
        query = catalog_query(value("second"), gateway.namespace)
        key = gateway.scoped_cache.key(gateway.namespace, query)
        saved = gateway.cache.store.get(key)
        gateway.cache.store.put(key, replace(saved, action=replacement))
        gateway.begin_turn(catalog=True)
        request(gateway, "second")
        assert gateway.summary()["inference_bypassed"] == 0
        assert gateway.summary()["model_requests"] == 2
        assert events[-1][1]["candidate_rejection"] == "invalid_candidate"
    finally:
        gateway.close()


@pytest.mark.parametrize("failure", ["AGENT_DENIED", "AUTHORITY_CHANGED", "STALE_SNAPSHOT"])
def test_current_guard_failure_blocks_scoped_reuse_and_model(failure):
    from tests.agents.codex.test_model_gateway import fixture_gateway

    allowed = [True]

    def guard():
        if not allowed[0]:
            raise ValueError(failure)

    gateway, _, events = fixture_gateway(guard=guard)
    gateway.upstream = lambda *_: (
        200,
        response_sse(action_response(ToolAction("list_files", "{}"))),
        None,
    )
    try:
        gateway.begin_turn(catalog=True)
        request(gateway, "first")
        gateway.tool_completed("list_files", {}, True)
        allowed[0] = False
        gateway.begin_turn(catalog=True)
        with pytest.raises(ValueError, match=failure):
            request(gateway, "next feature")
        assert gateway.hits == 0 and gateway.model_requests == 1
        assert events[-1][1]["model_dispatched"] is False
    finally:
        gateway.close()
