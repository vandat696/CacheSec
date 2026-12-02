import json

import pytest

from cachesec.codex_demo.workspace_trace import read_trace
from cachesec.tool_prediction import ToolPredictor, ToolSequence, ToolStep


def sequence(source, tools, partition="scope"):
    return ToolSequence(source, partition, tuple(ToolStep(t, "success") for t in tools))


def test_frozen_prediction_and_frequency_baseline():
    predictor = ToolPredictor((sequence("train", ["search", "read", "test"]),))
    report = predictor.evaluate((sequence("held-out", ["search", "read", "edit"]),))
    assert report["predicted"] == 3 and report["matched"] == 2
    assert report["rows"][-1]["predicted"] == "test"
    assert report["rows"][-1]["frequency_baseline"] is None  # tied baseline abstains
    assert report["inference_bypassed"] == 0 and report["token_savings"] is None
    assert predictor.evaluate((sequence("held-out", ["search", "read", "edit"]),)) == report


def test_scope_and_failed_outcome_do_not_reuse_success_transition():
    predictor = ToolPredictor((sequence("train", ["search", "read"]),))
    assert predictor.predict("other", ()) is None
    assert predictor.predict("scope", (ToolStep("search", "failed"),)) is None


def test_tie_and_unseen_state_abstain():
    predictor = ToolPredictor((sequence("a", ["search", "read"]),
                               sequence("b", ["search", "test"])))
    assert predictor.predict("scope", (ToolStep("search", "success"),)) is None
    assert predictor.predict("scope", (ToolStep("unknown", "success"),)) is None
    with pytest.raises(ValueError, match="OVERLAP"):
        predictor.evaluate((sequence("a", ["search"]),))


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
        event("tool_end", call_id="1", tool="search", success=True,
              result={"content": "private source"}),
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


@pytest.mark.parametrize("extra", [
    {"kind": "tool_start", "data": {"call_id": "2", "tool": "read"}},
    {"kind": "user", "data": {"text": "new goal"}},
    {"kind": "error", "data": {"code": "failed"}},
])
def test_parallel_steered_or_failed_turn_is_not_a_sequential_sample(tmp_path, extra):
    sequences, skipped = read_trace(trace(tmp_path, [extra]))
    assert not sequences and len(skipped) == 1
