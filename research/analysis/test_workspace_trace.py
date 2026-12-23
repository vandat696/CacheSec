import json

import pytest

from agenticache.tool_prediction import ToolPredictor
from research.analysis.workspace_trace import read_trace


def trace(tmp_path, extra=()):
    def event(kind, **data):
        return {"kind": kind, "data": data}

    rows = [
        {"owner": "private-owner"},
        event("ready", cli_version="test", model="model", manifest_digest="source"),
        event("user", text="private prompt"),
        event("turn", turn_id="t", status="inProgress"),
        event("tool_start", call_id="1", tool="search", arguments={"query": "secret"}),
        *extra,
        event(
            "tool_end",
            call_id="1",
            tool="search",
            success=True,
            result={"content": "private source"},
        ),
        event("turn", turn_id="t", status="completed"),
    ]
    path = tmp_path / "trace.jsonl"
    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    return path


def test_trace_excludes_content_and_copied_trace_identity(tmp_path):
    path = trace(tmp_path)
    sequences, skipped = read_trace(path)
    assert not skipped and len(sequences) == 1
    assert "private" not in repr(sequences) and "secret" not in repr(sequences)
    copy = tmp_path / "copy.jsonl"
    copy.write_bytes(path.read_bytes())
    with pytest.raises(ValueError, match="OVERLAP"):
        ToolPredictor(tuple(sequences)).evaluate(tuple(read_trace(copy)[0]))


@pytest.mark.parametrize(
    "extra",
    [
        {"kind": "tool_start", "data": {"call_id": "2", "tool": "read"}},
        {"kind": "user", "data": {"text": "new goal"}},
        {"kind": "error", "data": {"code": "failed"}},
    ],
)
def test_parallel_steered_or_failed_turn_is_not_a_sequential_sample(tmp_path, extra):
    sequences, skipped = read_trace(trace(tmp_path, [extra]))
    assert not sequences and len(skipped) == 1
