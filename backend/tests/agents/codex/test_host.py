"""Protocol double tests for cancellation, steering and tool admission."""

import threading
from types import SimpleNamespace

import pytest

from app.agents.codex.control_tools import ToolFailure
from app.agents.codex.host import CodexHost
from cachesec.live_tool_shadow import LiveToolShadow


def host_fixture():
    host = CodexHost.__new__(CodexHost)
    host.thread, host.turn = "thread-a", "turn-a"
    host.cancelled = threading.Event()
    host.calls, host.count, host.completed_turns = set(), 0, set()
    host.started = None
    records, executed, events = [], [], []

    def call(method, params):
        records.append((method, params))
        return {"turn": {"id": "turn-b", "status": "inProgress"}}

    host.server = SimpleNamespace(call=call, send=records.append)
    host.tools = SimpleNamespace(
        check=lambda: None,
        tool_lock=threading.Lock(),
        edits=0,
        execute=lambda name, args: executed.append((name, args)) or {"ok": True},
    )
    host.emit = lambda kind, data: events.append((kind, data))
    host.shadow = LiveToolShadow(host.emit)
    return host, records, executed, events


def tool_call(**overrides):
    return {
        "id": 8,
        "method": "item/tool/call",
        "params": {
            "threadId": "thread-a",
            "turnId": "turn-a",
            "callId": "call-a",
            "tool": "list_files",
            "arguments": {},
            **overrides,
        },
    }


def test_tool_is_bound_to_thread_turn_and_single_call():
    host, records, executed, _ = host_fixture()
    host.tool(tool_call(threadId="other"))
    host.tool(tool_call(turnId="old"))
    assert not executed
    host.tool(tool_call())
    host.tool(tool_call())
    assert executed == [("list_files", {})]
    assert records[-1]["result"]["success"] is False


def test_stop_interrupts_same_turn_and_blocks_subsequent_tools():
    host, records, executed, _ = host_fixture()
    host.command({"action": "stop"})
    assert records[0] == ("turn/interrupt", {"threadId": "thread-a", "turnId": "turn-a"})
    host.tool(tool_call())
    assert not executed


def test_active_turn_steers_and_completed_turn_continues_same_thread():
    host, records, _, _ = host_fixture()
    host.command({"action": "send", "prompt": "focus on tests"})
    assert records[0][0] == "turn/steer"
    assert records[0][1]["expectedTurnId"] == "turn-a"
    host.turn = None
    host.command({"action": "send", "prompt": "continue"})
    assert records[1][0] == "turn/start"
    assert records[1][1]["threadId"] == "thread-a"


def test_no_new_turn_while_previous_tool_is_stopping():
    host, records, _, _ = host_fixture()
    host.turn = None
    with host.tools.tool_lock:
        with pytest.raises(ToolFailure, match="PREVIOUS_TOOL_STOPPING"):
            host.command({"action": "send", "prompt": "continue"})
    assert not records


def test_unknown_server_approval_request_never_grants_permission():
    host, records, executed, _ = host_fixture()
    host.tool({"id": 9, "method": "item/commandExecution/requestApproval", "params": {}})
    assert records[0]["error"]["code"] == -32601
    assert not executed


def test_old_thread_model_request_is_rejected_before_reuse_or_forwarding():
    host, _, _, _ = host_fixture()
    host.verify_model_request({"client_metadata": {"thread_id": "thread-a"}})
    with pytest.raises(ToolFailure, match="CODEX_MODEL_REQUEST_SCOPE_CHANGED"):
        host.verify_model_request({"client_metadata": {"thread_id": "old-thread"}})
    with pytest.raises(ToolFailure, match="CODEX_MODEL_REQUEST_SCOPE_CHANGED"):
        host.verify_model_request({})


def test_namespace_binds_change_configuration_and_never_contains_control_credential():
    host, _, _, _ = host_fixture()
    host.setup = {"token": "fixture-private-control-credential"}
    host.tools.repository = {"repository_identity": "fixture-repo"}
    host.tools.snapshot = {"manifest_digest": "same-source"}
    host.tools.config = {"test_profile": "profile-a"}
    original = host.cache_namespace()
    assert host.setup["token"] not in original
    host.tools.config = {"test_profile": "profile-b"}
    assert host.cache_namespace() != original


def test_shadow_predictions_are_not_sent_to_model_or_used_to_dispatch():
    host, records, executed, events = host_fixture()
    host.shadow.begin()
    host.tool(tool_call())
    host.shadow.finish("completed")
    host.shadow.begin()
    host.tool(tool_call(callId="call-b", tool="read_file", arguments={"path": "current"}))
    host.shadow.finish("completed")
    assert executed[-1] == ("read_file", {"path": "current"})
    assert records[-1]["result"]["contentItems"][0]["text"] == '{"ok": true}'
    assert events[-1][1]["predicted"] == 1
    assert events[-1][1]["matched"] == 0
