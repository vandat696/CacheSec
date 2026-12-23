"""Actual model input, selective read availability and advice delivery are independent facts."""

import copy
import json

import pytest

from app.agents.codex.advice_delivery import FRAME, AdviceDelivery
from app.agents.codex.model_gateway import PreparedInference
from app.agents.codex.read_context import ModelReadContext, covers
from app.agents.codex.responses_wire import canonical
from app.agents.codex.source_read import source_read


def request(*outputs):
    return {
        "model": "fixture",
        "stream": True,
        "input": [{"type": "custom_tool_call_output", "output": value} for value in outputs]
        + [{"role": "user", "content": "the actual task"}],
    }


def recommendation(path="app.py", **changes):
    return {
        "action": {"tool": "read_file", "arguments": {"path": path}},
        "deferred": False,
        "observations": 2,
        "failures": 0,
        "reasons": ["task_quality_unassessed"],
        "followed_by_edit": 2,
        "followed_by_read": 0,
        **changes,
    }


def test_projected_range_is_verified_in_model_input_without_claiming_the_rest_of_file():
    raw = b"first\r\nsecond\r\nthird\r\n"
    first = source_read(raw, {"path": "app.py", "start_line": 1, "end_line": 2})
    tracker = ModelReadContext()
    tracker.record("read-1", first)
    # Arbitrary output keys and runtime headers must not hide the actual projected text.
    value = request("Runtime header\nOutput:\n" + json.dumps({"selected": first["content"]}))
    available, evidence = tracker.available(value, {"app.py": raw})
    assert evidence == {"read-1"}
    assert covers(available, "app.py", 1, 2)
    assert not covers(available, "app.py", 1, 3)
    last = source_read(raw, {"path": "app.py", "start_line": 3, "end_line": 3})
    tracker.record("read-2", last)
    available, _ = tracker.available(request(first["content"], last["content"]), {"app.py": raw})
    assert covers(available, "app.py", 1, 3)


def test_tool_receipt_without_content_and_user_text_do_not_prove_read_availability():
    raw = b"first\nsecond\n"
    result = source_read(raw, {"path": "app.py"})
    tracker = ModelReadContext()
    tracker.record("r", result)
    assert (
        tracker.available(request(json.dumps({**result, "content": ""})), {"app.py": raw})[0] == {}
    )
    assert (
        tracker.available({"input": [{"role": "user", "content": raw.decode()}]}, {"app.py": raw})[
            0
        ]
        == {}
    )
    assert tracker.available(request("first\n"), {"app.py": raw})[0] == {}
    assert tracker.available(request(raw.decode()), {"app.py": raw + b"changed"})[0] == {}
    assert tracker.available(request(), {"app.py": raw})[0] == {}  # Compacted-away output.


def test_a_trailing_blank_line_is_not_silently_declared_visible():
    raw = b"code\n\n"
    tracker = ModelReadContext()
    tracker.record("r", source_read(raw, {"path": "app.py"}))
    assert tracker.available(request("code\n"), {"app.py": raw})[0] == {}
    assert covers(tracker.available(request(raw.decode()), {"app.py": raw})[0], "app.py", 1, 2)


def test_advice_before_task_does_not_rewrite_user_or_privileged_instructions():
    events, delivery = [], None
    delivery = AdviceDelivery(lambda *event: events.append(event))
    value = request()
    value["instructions"] = "keep this"
    original = copy.deepcopy(value)
    prepared = delivery.prepare(value, "decision", [], [recommendation()])
    assert value == original
    assert prepared.request["input"][-1] == value["input"][-1]
    assert prepared.request["input"][0]["role"] == "user"
    assert prepared.request["instructions"] == "keep this"
    assert FRAME in prepared.request["input"][0]["content"][0]["text"]
    assert prepared.advice_count == 1 and prepared.advice_bytes > 0
    assert events == []  # Preparation alone is not a delivered hint.
    delivery.finished("decision", prepared, dispatched=True, status=200, request_digest="effective")
    delivery.chosen("decision", "call-1", "read_file", {"path": "app.py"}, "model")
    delivery.chosen("decision", "call-2", "read_file", {"path": "app.py"}, "model")
    delivery.outcome("call-1", False, 12)
    assert delivery.summary()["first_tool_choices"] == 1  # A batch is one model choice.
    assert delivery.summary()["matched_first_choices"] == 1
    assert delivery.summary()["task_quality"] == "unknown"
    assert any(kind == "advice_tool_result" and data["success"] is False for kind, data in events)


@pytest.mark.parametrize("dispatched,status", [(False, 200), (True, 429)])
def test_bypass_or_failed_dispatch_does_not_get_credit_for_a_model_following_advice(
    dispatched, status
):
    events = []
    delivery = AdviceDelivery(lambda *event: events.append(event))
    prepared = delivery.prepare(request(), "d", [], [recommendation()])
    delivery.finished("d", prepared, dispatched=dispatched, status=status, request_digest="hash")
    delivery.chosen("d", "call", "read_file", {"path": "app.py"}, "model")
    assert delivery.summary()["matched_first_choices"] == 0
    assert delivery.summary()["accepted_requests"] == 0
    if not dispatched:
        assert not any(kind == "action_advice" for kind, _ in events)


def test_selecting_a_deferred_alternative_is_reported_separately_from_quality():
    events = []
    delivery = AdviceDelivery(lambda *event: events.append(event))
    prepared = delivery.prepare(request(), "d", [], [recommendation(deferred=True)])
    delivery.finished("d", prepared, dispatched=True, status=200, request_digest="hash")
    delivery.chosen("d", "call", "read_file", {"path": "app.py"}, "model")
    delivery.outcome("call", True, 1)
    stats = delivery.summary()
    assert stats["matched_first_choices"] == stats["selected_deferred_first_choices"] == 1
    assert stats["task_quality"] == "unknown"
    assert stats["injected_context_bytes"] == prepared.context_bytes > prepared.advice_bytes


def test_advice_is_bounded_stable_and_does_not_remove_history_to_fit(monkeypatch):
    from app.agents.codex import advice_delivery

    events = []
    delivery = AdviceDelivery(lambda *event: events.append(event))
    value = request("keep this tool output")
    rows = [recommendation(f"file-{i}.py") for i in range(8)]
    prepared = delivery.prepare(value, "d1", [], rows)
    assert prepared.advice_count == 3 and prepared.advice_bytes <= 2048
    assert prepared.advice_id == delivery.prepare(value, "d2", [], rows).advice_id
    assert prepared.request["input"][:-2] == value["input"][:-1]
    assert prepared.request["input"][-1] == value["input"][-1]
    monkeypatch.setattr(advice_delivery, "MAX_BODY", len(canonical(value).encode()))
    omitted = delivery.prepare(value, "d3", [], rows)
    assert omitted.request == value and omitted.advice_count == 0
    assert "d3" not in delivery.packets
    assert events[-1] == ("advice_omitted", {"decision_id": "d3", "reason": "request_limit"})


def test_effective_request_is_the_cache_key_but_comparison_keeps_base_input_separate():
    from tests.agents.codex.test_model_gateway import PATH, fixture_gateway, resolve

    gateway, calls, events = fixture_gateway()
    state = ["a"]
    gateway.prepare_request = lambda value, _: PreparedInference(
        {
            **value,
            "input": [{"role": "user", "content": state[0]}, *value["input"]],
        },
        state[0],
        1,
        1,
    )
    completed = []
    gateway.inference_finished = lambda *args, **kwargs: completed.append(kwargs)
    try:
        resolve(gateway)
        gateway.tool_completed("read_file", {"path": PATH}, True)
        state[0] = "b"
        resolve(gateway)
        state[0] = "a"
        resolve(gateway)
        assert len(calls) == 2 and gateway.hits == 1
        assert [row["dispatched"] for row in completed] == [True, True, False]
        first = next(data for kind, data in events if kind == "model_request")
        assert first["base_request_digest"] == gateway.initial_request_digest
        assert first["request_digest"] != first["base_request_digest"]
        assert calls[0]["input"][0]["content"] == "a"  # Actual upstream body, not a tool field.
    finally:
        gateway.close()


def test_authority_guard_runs_before_preparation_and_source_change_during_it_blocks_dispatch():
    from tests.agents.codex.test_model_gateway import fixture_gateway, resolve

    def denied():
        raise ValueError("AGENT_DENIED")

    gateway, calls, _ = fixture_gateway(guard=denied)
    gateway.prepare_request = lambda *_: pytest.fail("looked up hints before authorization")
    try:
        with pytest.raises(ValueError, match="AGENT_DENIED"):
            resolve(gateway)
        assert calls == []
        gateway.check = lambda: None
        state = ["source-a"]
        gateway.dependencies = lambda: state[0]

        def mutate(value, _):
            state[0] = "source-b"
            return PreparedInference(value)

        gateway.prepare_request = mutate
        with pytest.raises(ValueError, match="CACHE_DEPENDENCIES_CHANGED"):
            resolve(gateway)
        assert calls == []
    finally:
        gateway.close()


def test_late_context_preserves_history_current_task_and_tool_pairs():
    delivery = AdviceDelivery(lambda *_: None)
    prefix = [
        {"type": "additional_tools", "tools": [{"name": "read_file"}]},
        {"role": "user", "content": "earlier"},
        {"role": "assistant", "content": "done"},
    ]
    tail = [
        {"role": "user", "content": "current"},
        {"type": "function_call", "name": "read_file", "call_id": "x"},
        {"type": "function_call_output", "output": "text", "call_id": "x"},
    ]
    for rows in ([], [recommendation()]):
        value = {"input": prefix + tail}
        prepared = delivery.prepare(value, "d", [{"path": "known.py"}], rows)
        items = prepared.request["input"]
        assert items[: len(prefix)] == prefix
        assert items[len(prefix) + 1 :] == tail
        assert value["input"] == prefix + tail
    no_task = {"input": tail[1:]}
    assert delivery.prepare(no_task, "x", [], [recommendation()]).request == no_task


def test_advice_deduplicates_only_after_acceptance_and_resets_on_new_turn():
    delivery = AdviceDelivery(lambda *_: None)
    rows = [recommendation()]
    first = delivery.prepare(request(), "first", [], rows)
    delivery.finished("first", first, dispatched=True, status=429, request_digest="failed")
    retry = delivery.prepare(request(), "retry", [], rows)
    assert retry.advice_count == 1
    delivery.finished("retry", retry, dispatched=True, status=200, request_digest="ok")
    assert delivery.prepare(request(), "repeat", [], rows).request == request()
    new = delivery.prepare(request(), "new", [], rows + [recommendation("other.py")])
    assert new.advice_count == 1 and "other.py" in str(new.request)
    delivery.reset()
    assert delivery.prepare(request(), "next", [], rows).advice_count == 1


def test_one_hundred_candidates_do_not_expand_the_model_context():
    delivery = AdviceDelivery(lambda *_: None)
    rows = [recommendation(f"file-{i}.py") for i in range(100)]
    small = delivery.prepare(request(), "small", [], rows[:3])
    full = delivery.prepare(request(), "full", [], rows)
    assert full.request == small.request
    assert full.advice_count == 3 and full.advice_bytes <= 2048


@pytest.mark.parametrize("cached", [0, 4992, None])
def test_gateway_preserves_schema_order_and_measures_provider_reuse(cached):
    from app.agents.codex.responses_wire import response_sse
    from tests.agents.codex.test_model_gateway import fixture_gateway, resolve

    sent = []

    def upstream(body, headers):
        sent.append(json.loads(body))
        details = {} if cached is None else {"cached_tokens": cached}
        response = {"output": [], "usage": {"input_tokens_details": details}}
        return 200, response_sse(response), None

    gateway, _, events = fixture_gateway(mode="off", upstream=upstream)
    delivery = AdviceDelivery(lambda *_: None)
    gateway.prepare_request = lambda value, decision: delivery.prepare(
        value, decision, [{"path": "app.py"}], []
    )
    try:
        resolve(gateway)
        assert list(sent[0]["tools"][0]) == ["type", "name"]
        event = next(item for name, item in events if name == "model_request")
        assert event["provider_cached_tokens"] == cached
        assert event["advice_count"] == 0
    finally:
        gateway.close()
