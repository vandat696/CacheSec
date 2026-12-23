import pytest

from agenticache.tool_prediction import ToolPredictor, ToolSequence, ToolStep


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
    predictor = ToolPredictor(
        (sequence("a", ["search", "read"]), sequence("b", ["search", "test"]))
    )
    assert predictor.predict("scope", (ToolStep("search", "success"),)) is None
    assert predictor.predict("scope", (ToolStep("unknown", "success"),)) is None
    with pytest.raises(ValueError, match="OVERLAP"):
        predictor.evaluate((sequence("a", ["search"]),))
