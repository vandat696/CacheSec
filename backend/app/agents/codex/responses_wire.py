"""Responses SSE framing for an admitted tool decision, without replaying reasoning."""

import hashlib
import json
import re
from uuid import uuid4

from agenticache.contracts import ToolAction
from app.agents.codex.call_graph import canonical_call_graph
from app.agents.codex.source_read import valid_read_arguments


def canonical(value) -> str:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    )


def digest(value) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def request_digest(request: dict) -> str:
    # Preserve instruction text, tool arguments/results and unknown fields.
    # Complete call/result graphs can rename opaque IDs bijectively, never remove links.
    value = {k: v for k, v in request.items() if k != "prompt_cache_key"}
    if isinstance(value.get("input"), list):
        value["input"] = [
            {k: v for k, v in item.items() if k != "id"}
            if item.get("type") in {"message", "additional_tools"}
            else item
            for item in value["input"]
        ]
    if isinstance(value.get("client_metadata"), dict):
        volatile = {
            "session_id",
            "thread_id",
            "turn_id",
            "root_turn_id",
            "x-codex-window-id",
            "x-codex-installation-id",
        }
        metadata = {k: v for k, v in value["client_metadata"].items() if k not in volatile}
        if isinstance(metadata.get("x-codex-turn-metadata"), str):
            turn = json.loads(metadata["x-codex-turn-metadata"])
            volatile |= {
                "installation_id",
                "window_id",
                "context_window_id",
                "turn_started_at_unix_ms",
            }
            metadata["x-codex-turn-metadata"] = {k: v for k, v in turn.items() if k not in volatile}
        value["client_metadata"] = metadata
    return digest(canonical_call_graph(value))


def admitted_action(response: dict, permitted: frozenset[str]) -> ToolAction | None:
    if response.get("status") != "completed":
        return None
    output = response.get("output")
    if not isinstance(output, list):
        return None
    # A mixed response is not a single cached decision. Never save/replay reasoning or prose.
    calls = [item for item in output if item.get("type") != "reasoning"]
    if len(calls) != 1:
        return None
    call = calls[0]
    if call.get("namespace") not in (None, "functions"):
        return None
    try:
        name = call["name"]
        if call.get("type") == "function_call":
            args = json.loads(call["arguments"])
        elif call.get("type") == "custom_tool_call" and name == "exec":
            args = {"input": call["input"]}
            if call.get("namespace") is not None:
                args["namespace"] = call["namespace"]
        else:
            return None
    except (KeyError, TypeError, ValueError):
        return None
    if not valid_action(name, args, permitted):
        return None
    return ToolAction(name, canonical(args))


def valid_action(name, args, permitted: frozenset[str]) -> bool:
    if not isinstance(args, dict):
        return False
    if name == "exec":
        return code_mode_read(args, permitted) is not None
    if name == "list_files":
        return not args
    if name == "read_file":
        return valid_read_arguments(args) and args["path"] in permitted
    if name == "search_source":
        return (
            set(args) == {"query"}
            and isinstance(args["query"], str)
            and 1 <= len(args["query"]) <= 200
        )
    return False


def admission_result(response: dict | None, permitted: frozenset[str]):
    """Explain abstention without admitting a subset of a mixed model decision."""
    if not response or response.get("status") != "completed":
        return None, "response_not_completed"
    action = admitted_action(response, permitted)
    if action:
        return action, "eligible_read"
    output = response.get("output")
    if not isinstance(output, list):
        return None, "invalid_response_output"
    calls = [item for item in output if item.get("type") != "reasoning"]
    if len(calls) != 1:
        return None, "multiple_output_items" if calls else "no_tool_decision"
    call = calls[0]
    if call.get("type") == "message":
        return None, "final_or_narrative_response"
    if call.get("name") == "exec":
        return None, "unsupported_tool_program"
    if call.get("name") not in {"list_files", "search_source", "read_file"}:
        return None, "non_read_tool"
    return None, "invalid_read_arguments"


def code_mode_read(args: dict, permitted: frozenset[str]) -> ToolAction | None:
    """Recognize one fixed read/identity-output grammar; never evaluate JavaScript.

    All other programs, comments, extra calls, expressions and projections abstain.
    Codex still executes the original wrapper through its ordinary code-mode runtime.
    """
    script = args.get("input")
    if (
        not {"input"} <= set(args) <= {"input", "namespace"}
        or args.get("namespace") not in (None, "functions")
        or not isinstance(script, str)
        or len(script) > 4096
    ):
        return None
    match = re.fullmatch(
        r"\s*const\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*await\s+tools\."
        r"(list_files|search_source|read_file)\s*\((\{[^\n]*\})\)\s*;\s*text\(\1\)\s*;?\s*",
        script,
    )
    if not match:
        return None
    raw = match[3]
    try:
        value = json.loads(raw)
    except ValueError:
        field = re.fullmatch(r'\{\s*(path|query)\s*:\s*("(?:[^"\\]|\\.)*")\s*\}', raw)
        if not field:
            return None
        try:
            value = {field[1]: json.loads(field[2])}
        except ValueError:
            return None
    if not valid_action(match[2], value, permitted):
        return None
    return ToolAction(match[2], canonical(value))


def executed_action(action: ToolAction, permitted: frozenset[str]) -> ToolAction | None:
    if action.name == "exec":
        return code_mode_read(json.loads(action.arguments_json), permitted)
    return action


def action_response(action: ToolAction) -> dict:
    result = {
        "id": "resp_cachesec_" + uuid4().hex,
        "object": "response",
        "status": "completed",
        "output": [
            {
                "type": "function_call",
                "id": "fc_" + uuid4().hex,
                "call_id": "call_" + uuid4().hex,
                "name": action.name,
                "arguments": action.arguments_json,
                "status": "completed",
            }
        ],
        # This response invokes no model; zero here is transport accounting, not savings.
        "usage": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
    }
    if action.name == "exec":
        item = result["output"][0]
        item["type"] = "custom_tool_call"
        item["id"] = "ctc_" + uuid4().hex
        item["input"] = json.loads(action.arguments_json)["input"]
        namespace = json.loads(action.arguments_json).get("namespace")
        if namespace is not None:
            item["namespace"] = namespace
        del item["arguments"]
    return result


def response_sse(response: dict) -> bytes:
    events = [
        {
            "type": "response.created",
            "response": {**response, "status": "in_progress", "output": []},
        },
        *(
            {"type": "response.output_item.done", "output_index": i, "item": item}
            for i, item in enumerate(response["output"])
        ),
        {"type": "response.completed", "response": response},
    ]
    return b"".join(("data: " + canonical(event) + "\n\n").encode() for event in events)


def completed_response(payload: bytes) -> dict | None:
    completed = None
    items = []
    try:
        for block in payload.decode("utf-8").replace("\r\n", "\n").split("\n\n"):
            data = "\n".join(line[6:] for line in block.splitlines() if line.startswith("data: "))
            if not data or data == "[DONE]":
                continue
            event = json.loads(data)
            if event.get("type") == "response.output_item.done":
                items.append(event["item"])
            if event.get("type") == "response.completed":
                completed = event.get("response")
    except (ValueError, UnicodeError, AttributeError):
        return None
    if isinstance(completed, dict):
        return {**completed, "output": completed.get("output") or items}
    return None
