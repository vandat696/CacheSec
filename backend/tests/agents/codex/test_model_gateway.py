"""Exact action admission, source/authority failures and private HTTP boundary."""

import json
import urllib.error
import urllib.request

import pytest

from agenticache.contracts import ToolAction
from agenticache.storage.memory_action_decisions import MemoryActionDecisionStore
from app.agents.codex.model_gateway import ModelGateway, OpenAIResponsesUpstream
from app.agents.codex.responses_wire import action_response, canonical, response_sse

PATH = "source/validation.py"


def fixture_gateway(mode="verified", cache=None, guard=None, upstream=None):
    calls, events = [], []
    action = ToolAction("read_file", canonical({"path": PATH}))

    def model(body, headers):
        calls.append(json.loads(body))
        return 200, response_sse(action_response(action)), None

    gateway = ModelGateway(
        mode=mode,
        cache=cache or MemoryActionDecisionStore(),
        namespace="verified-binding-a",
        check=guard or (lambda: None),
        permitted=frozenset({PATH}),
        upstream=upstream or model,
        emit=lambda *event: events.append(event),
    )
    return gateway, calls, events


def resolve(gateway, prompt="task"):
    request = {
        "model": "fixture-model",
        "input": [{"role": "user", "content": prompt}],
        "stream": True,
        "tools": [{"type": "function", "name": "read_file"}],
    }
    return gateway.resolve(request, canonical(request).encode(), {})


@pytest.mark.parametrize("mode", ["off", "verified"])
def test_quota_failure_keeps_safe_code_and_counts_the_failed_request(mode):
    raw = b'{"error":{"type":"usage_limit_reached","message":"PRIVATE","plan_type":"PRIVATE"}}'
    gateway, _, events = fixture_gateway(mode=mode, upstream=lambda *_: (429, raw, None))
    try:
        status, payload, _ = resolve(gateway)
        assert status == 429 and b"PRIVATE" not in payload
        assert json.loads(payload)["error"]["type"] == "usage_limit_reached"
        assert gateway.last_failure == "CODEX_QUOTA_EXCEEDED"
        request = next(data for kind, data in events if kind == "model_request")
        assert request["provider_error"] == "CODEX_QUOTA_EXCEEDED"
        assert request["model_dispatched"] is True
        assert gateway.summary()["model_requests"] == 1
        assert gateway.summary()["admitted"] == 0
        assert gateway.summary()["inference_bypassed"] == 0
        gateway.upstream = lambda *_: (200, response_sse({"output": []}), None)
        resolve(gateway, "after reset")
        assert gateway.last_failure is None
    finally:
        gateway.close()


def test_admission_requires_successful_real_tool_and_reuse_does_not_call_model():
    store = MemoryActionDecisionStore()
    gateway, calls, _ = fixture_gateway(cache=store)
    try:
        resolve(gateway)
        resolve(gateway)  # Not admitted before tool execution.
        assert len(calls) == 2
        resolve(gateway)
        gateway.tool_completed("read_file", {"path": PATH}, True)
        resolve(gateway)
        assert len(calls) == 3
        assert gateway.summary()["inference_bypassed"] == 1
        resolve(gateway, "different task")
        assert len(calls) == 4
    finally:
        gateway.close()


@pytest.mark.parametrize("success,name", [(False, "read_file"), (True, "run_tests")])
def test_failed_or_different_tool_does_not_admit(success, name):
    gateway, calls, _ = fixture_gateway()
    try:
        resolve(gateway)
        gateway.tool_completed(name, {"path": PATH}, success)
        gateway.mode = "verified"
        resolve(gateway)
        assert len(calls) == 2
        assert gateway.summary()["admitted"] == 0
    finally:
        gateway.close()


def test_pending_decision_cannot_be_admitted_after_a_later_model_request():
    gateway, _, _ = fixture_gateway()
    try:
        resolve(gateway)
        gateway.upstream = lambda *_: (
            200,
            response_sse({"output": [], "status": "completed"}),
            None,
        )
        resolve(gateway)
        gateway.tool_completed("read_file", {"path": PATH}, True)
        assert gateway.summary()["admitted"] == 0
    finally:
        gateway.close()


def test_off_neither_looks_up_nor_admits():
    class ForbiddenStore:
        def get(self, key):
            raise AssertionError("off looked up")

        def put(self, key, value):
            raise AssertionError("off admitted")

    gateway, calls, _ = fixture_gateway(mode="off", cache=ForbiddenStore())
    try:
        resolve(gateway)
        gateway.tool_completed("read_file", {"path": PATH}, True)
        assert len(calls) == 1
    finally:
        gateway.close()


def test_revoked_authority_blocks_cached_action_and_upstream():
    allowed = True

    def check():
        if not allowed:
            raise ValueError("REVOKED")

    gateway, calls, _ = fixture_gateway(guard=check)
    try:
        resolve(gateway)
        gateway.tool_completed("read_file", {"path": PATH}, True)
        gateway.mode = "verified"
        allowed = False
        with pytest.raises(ValueError, match="REVOKED"):
            resolve(gateway)
        assert len(calls) == 1
    finally:
        gateway.close()


def test_loopback_rejects_unknown_path_origin_and_encoding():
    gateway, calls, _ = fixture_gateway()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        for path, headers in [
            (gateway.base_url + "/responses", {"Origin": "http://evil.invalid"}),
            (gateway.base_url + "/responses", {"Content-Encoding": "gzip"}),
            (gateway.base_url + "/other", {}),
        ]:
            request = urllib.request.Request(path, data=b"", headers=headers)
            with pytest.raises(urllib.error.HTTPError) as error:
                opener.open(request, timeout=5)
            assert error.value.code == 403
        assert not calls
    finally:
        gateway.close()


def test_pair_refuses_a_different_initial_model_input_before_dispatch():
    gateway, calls, events = fixture_gateway(mode="verified")
    try:
        gateway.expected_initial_digest = "different-verified-input"
        with pytest.raises(ValueError, match="COMPARISON_INITIAL_INPUT_CHANGED"):
            resolve(gateway)
        with pytest.raises(ValueError, match="COMPARISON_INITIAL_INPUT_CHANGED"):
            resolve(gateway)
        assert not calls
        assert ("error", {"code": "COMPARISON_INITIAL_INPUT_CHANGED"}) in events
        assert events[-1][1]["cache_reason"] == "initial_input_changed"
    finally:
        gateway.close()


def test_upstream_uses_fixed_destination_and_never_forwards_cookie_or_client_url():
    from types import SimpleNamespace

    class Response:
        status = 200
        headers = {}

        def read(self, limit):
            return b"fixture-response"

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

    for chatgpt, destination in [
        (True, "https://chatgpt.com/backend-api/codex/responses"),
        (False, "https://api.openai.com/v1/responses"),
    ]:
        seen = []
        upstream = OpenAIResponsesUpstream(chatgpt=chatgpt)
        upstream.opener = SimpleNamespace(
            open=lambda request, **_: seen.append(request) or Response()
        )
        upstream(
            b"{}",
            {
                "Authorization": "Bearer fixture",
                "Cookie": "private-cookie",
                "Host": "evil.invalid",
                "User-Agent": "Codex-fixture",
                "X-Forwarded-Host": "evil.invalid",
            },
        )
        assert seen[0].full_url == destination
        headers = {key.lower(): value for key, value in seen[0].header_items()}
        assert headers["authorization"] == "Bearer fixture"
        assert headers["user-agent"] == "Codex-fixture"
        assert not ({"cookie", "host", "x-forwarded-host"} & headers.keys())


def test_upstream_failure_does_not_disclose_error_payload_or_admit_a_decision():
    gateway, _, _ = fixture_gateway(
        upstream=lambda *_: (429, b"private provider diagnostics", None)
    )
    try:
        status, body, _ = resolve(gateway)
        assert status == 429 and b"private" not in body
        assert gateway.summary()["model_requests"] == 1
        assert gateway.summary()["admitted"] == 0
    finally:
        gateway.close()


@pytest.mark.parametrize(
    "program,full",
    [
        ('const r = await tools.read_file({"path":"source/validation.py"}); text(r);', True),
        (
            'const r = await tools.read_file({"path":"source/validation.py"}); text(r.content);',
            False,
        ),
    ],
)
def test_experience_cost_and_visibility_are_only_attributed_to_a_single_complete_read(
    program, full
):
    action = ToolAction("exec", canonical({"input": program}))
    response = action_response(action)
    response["usage"] = {"input_tokens": 42, "output_tokens": 7}
    gateway, _, _ = fixture_gateway(upstream=lambda *_: (200, response_sse(response), None))
    try:
        resolve(gateway)
        gateway.decision_source("actual-call", "read_file", {"path": PATH})
        cost = gateway.tool_evidence("actual-call", "read_file", {"path": PATH})
        assert cost["full_result_visible"] is full
        assert cost["input_tokens"] == (42 if full else None)
        assert cost["output_tokens"] == (7 if full else None)
        assert (cost["model_ms"] is not None) is full
    finally:
        gateway.close()
