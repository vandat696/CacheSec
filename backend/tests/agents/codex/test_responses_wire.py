import copy
import json

import pytest

from app.agents.codex.responses_wire import admitted_action, code_mode_read, request_digest


def test_only_transport_ids_are_normalized_not_instructions_source_or_policy():
    request = {
        "model": "model-a",
        "prompt_cache_key": "session-a",
        "input": [{"type": "message", "id": "random-a", "content": "authorized-source-a"}],
        "client_metadata": {
            "thread_id": "thread-a",
            "x-codex-turn-metadata": json.dumps(
                {
                    "turn_id": "turn-a",
                    "turn_started_at_unix_ms": 1,
                    "sandbox_mode": "read-only",
                }
            ),
        },
    }
    changed = copy.deepcopy(request)
    changed["prompt_cache_key"] = "session-b"
    changed["input"][0]["id"] = "random-b"
    changed["client_metadata"]["thread_id"] = "thread-b"
    changed["client_metadata"]["x-codex-turn-metadata"] = json.dumps(
        {
            "turn_id": "turn-b",
            "turn_started_at_unix_ms": 2,
            "sandbox_mode": "read-only",
        }
    )
    assert request_digest(request) == request_digest(changed)
    for variant in [
        {**changed, "model": "model-b"},
        {**changed, "input": [{"type": "message", "id": "random-b", "content": "changed-source"}]},
        {**changed, "unknown_configuration": "different"},
        {
            **changed,
            "client_metadata": {"x-codex-turn-metadata": '{"sandbox_mode":"workspace-write"}'},
        },
    ]:
        assert request_digest(request) != request_digest(variant)


def test_additional_tools_fragment_ids_are_normalized_but_tool_schema_stays_exact():
    first = {
        "input": [
            {
                "type": "additional_tools",
                "id": "context-a",
                "role": "developer",
                "tools": [{"name": "read_file", "schema": "version-a"}],
            }
        ]
    }
    second = copy.deepcopy(first)
    second["input"][0]["id"] = "context-b"
    assert request_digest(first) == request_digest(second)
    second["input"][0]["tools"][0]["schema"] = "version-b"
    assert request_digest(first) != request_digest(second)


@pytest.mark.parametrize(
    "program",
    [
        "const r = await tools.run_tests({}); text(r);",
        'const r = await tools.read_file({path:"a.py"}); text(r.content);',
        'const r = await tools.read_file({path:"a.py"}); text(r); await tools.run_tests({});',
        "const r = await tools.read_file({path:process.env.HOME}); text(r);",
        'const r = await tools.read_file({path:"../.env"}); text(r);',
        'const r = await tools.read_file({path:"a.py"}); /* hidden code */ text(r);',
    ],
)
def test_code_mode_only_accepts_a_single_static_read_and_identity_output(program):
    assert code_mode_read({"input": program}, frozenset({"a.py"})) is None


def test_code_mode_read_is_recognized_without_evaluating_or_rewriting_program():
    program = 'const r = await tools.read_file({path:"a.py"}); text(r);\n'
    action = admitted_action(
        {
            "status": "completed",
            "output": [
                {
                    "type": "custom_tool_call",
                    "name": "exec",
                    "input": program,
                }
            ],
        },
        frozenset({"a.py"}),
    )
    assert action and action.name == "exec"
    assert json.loads(action.arguments_json)["input"] == program


@pytest.mark.parametrize(
    "output",
    [
        [{"type": "function_call", "namespace": "other", "name": "list_files", "arguments": "{}"}],
        [{"type": "custom_tool_call", "namespace": [], "name": "exec", "input": "text(1);"}],
        [{"type": "function_call", "name": "run_tests", "arguments": "{}"}],
        [{"type": "function_call", "name": "propose_change", "arguments": '{"content":"changed"}'}],
        [{"type": "function_call", "name": "read_file", "arguments": '{"path":"../.env"}'}],
        [{"type": "function_call", "name": "read_file", "arguments": "not JSON"}],
        [{"type": "message", "content": "test passed"}],
        [{"type": "function_call", "name": "list_files", "arguments": "{}"}] * 2,
        [
            {"type": "function_call", "name": "list_files", "arguments": "{}"},
            {"type": "message", "content": "extra semantics"},
        ],
    ],
)
def test_admission_excludes_writes_verdicts_text_multi_calls_and_outside_paths(output):
    assert admitted_action({"status": "completed", "output": output}, frozenset({"a.py"})) is None


def test_only_action_is_saved_never_reasoning_or_old_call_ids():
    action = admitted_action(
        {
            "status": "completed",
            "output": [
                {"type": "reasoning", "encrypted_content": "must-not-be-cached"},
                {
                    "type": "function_call",
                    "call_id": "old-call-id",
                    "name": "read_file",
                    "arguments": '{"path":"a.py"}',
                },
            ],
        },
        frozenset({"a.py"}),
    )
    assert action and action.name == "read_file"
    assert "must-not" not in repr(action) and "old-call-id" not in repr(action)
