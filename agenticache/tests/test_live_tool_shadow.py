import pytest

from agenticache.live_tool_shadow import LiveToolShadow


def setup():
    events = []
    return LiveToolShadow(lambda kind, data: events.append((kind, data))), events


def run(shadow, tool="read"):
    shadow.begin()
    shadow.requested("call", tool)
    shadow.completed("call", tool, "success")
    shadow.finish("completed")


def test_cold_warm_wrong_prediction_and_no_current_turn_learning():
    shadow, events = setup()
    run(shadow)
    assert events[-1][1]["predicted"] == 0
    run(shadow)
    assert events[-1][1]["matched"] == 1
    run(shadow, "search")
    assert events[-1][1]["predicted"] == 1
    assert events[-1][1]["matched"] == 0
    assert events[-1][1]["inference_bypassed"] == 0
    # A newly constructed session never imports another session's knowledge.
    other, other_events = setup()
    run(other)
    assert other_events[-1][1]["predicted"] == 0


@pytest.mark.parametrize("reason", ["steered", "interrupted", "tool_error", "authority_or_timeout"])
def test_invalidated_turn_cannot_train_or_score(reason):
    shadow, events = setup()
    shadow.begin()
    shadow.requested("a", "read")
    shadow.invalidate(reason)
    shadow.completed("a", "read", "success")
    shadow.finish("completed")
    assert not shadow.training
    assert events[-1][1]["evaluated"] == 0
    assert events[-1][1]["reason"] == reason


def test_overlapping_calls_invalidate_all_provisional_matches():
    shadow, events = setup()
    run(shadow)
    shadow.begin()
    shadow.requested("a", "read")
    shadow.requested("b", "search")
    shadow.completed("a", "read", "success")
    shadow.completed("b", "search", "success")
    shadow.finish("completed")
    assert len(shadow.training) == 1
    assert events[-1][1]["reason"] == "parallel"
    assert events[-1][1]["matched"] == 0


def test_prediction_precedes_call_and_terminal_unused_prediction_is_not_scored():
    shadow, events = setup()
    run(shadow)
    kinds = [kind for kind, _ in events]
    assert kinds == ["shadow_prediction", "shadow_match", "shadow_prediction", "shadow_summary"]
    assert events[-1][1]["evaluated"] == 1
    shadow.begin()
    shadow.finish("completed")
    assert events[-1][1]["evaluated"] == 0
    assert len(shadow.training) == 1
