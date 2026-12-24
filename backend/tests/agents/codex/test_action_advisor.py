"""Historical advice uses live scope and explicit evidence, never forced tool dispatch."""

import hashlib
import json
import sqlite3
from types import SimpleNamespace

import pytest

from agenticache.storage.memory_action_experiences import MemoryActionExperienceStore
from agenticache.storage.sqlite_action_experiences import SqliteActionExperienceStore
from app.agents.codex.action_advisor import CodexActionAdvisor, experience_scope
from app.agents.codex.cache_binding import dependencies
from app.agents.codex.control_tools import ToolFailure
from app.agents.codex.host import LOCAL_PROJECT_INSTRUCTIONS, SEQUENCE_PROJECT_INSTRUCTIONS
from app.agents.codex.source_read import source_read


def fixture(mode="verified"):
    events, state = [], {"allowed": True, "mode": mode, "scope": "scope-a"}

    def check():
        if not state["allowed"]:
            raise ToolFailure("AGENT_DENIED")

    tools = SimpleNamespace(
        contents={"app.py": b"initial", "other.py": b"other"},
        staged={},
        snapshot={"manifest_digest": "source-v1", "source_profile_digest": "p"},
        check=check,
    )
    store = MemoryActionExperienceStore(clock=lambda: 100)
    advisor = CodexActionAdvisor(
        tools,
        mode=lambda: state["mode"],
        scope=lambda: state["scope"],
        store=lambda: store,
        emit=lambda *event: events.append(event),
        clock=lambda: 100,
    )
    advisor.begin_turn("modify tasks priority")
    return advisor, tools, store, state, events


def read(advisor, tools, key="read", *, full=True, path="app.py", success=True):
    args = {"path": path}
    before = advisor.before(args)
    result = source_read(tools.contents[path], args)
    advisor.observe(
        "read_file",
        args,
        result,
        success,
        before=before,
        evidence_id=key,
        source="model",
        cost={"full_result_visible": full, "tool_ms": 10, "decision_id": key},
    )
    return result


def write(advisor, tools, *, path="app.py", success=True):
    args = {"path": path, "content": "changed"}
    before = advisor.before(args)
    if success:
        tools.contents[path] = b"changed"
        tools.snapshot["manifest_digest"] = "source-v2"
    advisor.observe(
        "write_file",
        args,
        {},
        success,
        before=before,
        evidence_id="write",
        source="model",
        cost={"tool_ms": 1},
    )


def test_local_experience_survives_restart_and_still_requires_access(tmp_path):
    path = tmp_path / "decisions.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE action_experiences_v1 (evidence_id TEXT, expires_at REAL)")
        db.execute("INSERT INTO action_experiences_v1 VALUES ('old', 50)")

    advisor, tools, *_ = fixture()
    first = SqliteActionExperienceStore(path, clock=lambda: 100)
    advisor.store = lambda: first
    read(advisor, tools)
    assert first.list("scope-a")[0].expires_at is None

    next_advisor, _, _, state, _ = fixture()
    next_advisor.clock = lambda: 100 + 365 * 86400
    reopened = SqliteActionExperienceStore(path, clock=next_advisor.clock)
    next_advisor.store = lambda: reopened
    (suggestion,) = next_advisor.recall()["recommendations"]
    assert suggestion["action"]["arguments"] == {"path": "app.py"}
    state["scope"] = "other"
    assert next_advisor.recall()["recommendations"] == []
    state.update(scope="scope-a", allowed=False)
    with pytest.raises(ToolFailure, match="AGENT_DENIED"):
        next_advisor.recall()
    with reopened.connection() as db:
        assert db.execute("SELECT * FROM action_experiences_v1").fetchall() == [("old", 50)]


def test_read_then_edit_learns_a_proxy_and_can_advise_next_prompt_on_changed_source():
    advisor, tools, store, _, events = fixture()
    read(advisor, tools)
    write(advisor, tools)
    stored = store.list("scope-a")
    assert len(stored) == 1 and stored[0].usefulness == "followed_by_edit"
    assert stored[0].source_digest != dependencies(tools)
    assert not hasattr(stored[0], "content")
    advisor.begin_turn("modify tasks statistics")
    assert advisor.recall()["recommendations"] == []
    advisor.begin_turn("modify tasks statistics in app.py")
    result = advisor.recall()
    assert result["status"] == "advice" and result["quality"] == "unassessed"
    assert result["recommendations"][0]["action"]["arguments"] == {"path": "app.py"}
    assert result["recommendations"][0]["followed_by_edit"] == 1
    assert any(kind == "experience_feedback" for kind, _ in events)


@pytest.mark.parametrize("full", [False, True])
def test_only_known_full_results_can_be_deferred_and_new_file_version_clears_that(full):
    advisor, tools, _, _, _ = fixture()
    read(advisor, tools, "first", full=full)
    read(advisor, tools, "second", full=full)
    advisor.begin_turn("modify tasks again in app.py")
    result = read(advisor, tools, "third", full=full)
    request = {
        "input": [
            {"role": "user", "content": "modify tasks again in app.py"},
            {"type": "custom_tool_call_output", "output": json.dumps(result) if full else "ini"},
        ]
    }
    prepared = advisor.before_inference(request, "model-next")
    assert prepared.advice_count == (0 if full else 1)
    assert advisor.recall()["recommendations"][0]["deferred"] is full
    tools.contents["other.py"] = b"unrelated edit"
    assert advisor.recall()["recommendations"][0]["deferred"] is full
    tools.contents["app.py"] = b"new version"
    assert advisor.recall()["recommendations"][0]["deferred"] is False
    advisor.begin_turn("another prompt")
    assert advisor.available == {}  # Availability must be recomputed from the new request.


@pytest.mark.parametrize("change", ["failed_write", "different_file", "changed_before_write"])
def test_no_false_read_edit_support(change):
    advisor, tools, store, _, _ = fixture()
    read(advisor, tools)
    if change == "changed_before_write":
        tools.contents["app.py"] = b"intervening edit"
    write(
        advisor,
        tools,
        path="other.py" if change == "different_file" else "app.py",
        success=change != "failed_write",
    )
    assert store.list("scope-a")[0].usefulness == "unknown"


def test_advice_respects_live_permissions_paths_and_scope():
    advisor, tools, _, state, _ = fixture()
    read(advisor, tools)
    advisor.begin_turn("tasks")
    state["allowed"] = False
    with pytest.raises(ToolFailure, match="AGENT_DENIED"):
        advisor.recall()
    state["allowed"] = True
    del tools.contents["app.py"]
    assert advisor.recall()["recommendations"] == []
    state["scope"] = "other-owner"
    assert advisor.recall()["recommendations"] == []
    assert experience_scope("repo", "model-a") != experience_scope("repo", "model-b")


def test_off_never_opens_reads_or_writes_experience_storage():
    advisor, tools, store, _, _ = fixture(mode="off")

    def forbidden():
        raise AssertionError("off accessed experience store")

    advisor.store = forbidden
    read(advisor, tools)
    write(advisor, tools)
    assert advisor.recall() == {"status": "disabled", "recommendations": []}
    assert store.list("scope-a") == ()


def test_model_projection_does_not_prove_full_visibility_and_no_forced_catalog_instruction():
    advisor, tools, _, _, _ = fixture()
    read(advisor, tools, full=False)
    assert advisor.available == {}
    assert "first call list_files" not in LOCAL_PROJECT_INSTRUCTIONS + SEQUENCE_PROJECT_INSTRUCTIONS
    assert advisor.target_digest("app.py") == hashlib.sha256(b"initial").hexdigest()


@pytest.mark.parametrize("name", ["search_source", "list_files"])
def test_discovery_then_read_tracks_a_progress_proxy_with_actual_step_distance(name):
    advisor, tools, store, _, _ = fixture()
    args = {"query": "initial"} if name == "search_source" else {}
    before = advisor.before(args)
    result = {"matches" if name == "search_source" else "files": [{"path": "app.py"}]}
    advisor.observe(
        name,
        args,
        result,
        True,
        before=before,
        evidence_id="discover",
        source="model",
        cost={"tool_ms": 3, "full_result_visible": True},
    )
    advisor.before({})  # An intervening recall/tool also costs a step.
    read(advisor, tools)
    expected = "search_template" if name == "search_source" else name
    evidence = next(item for item in store.list("scope-a") if item.action.name == expected)
    assert "initial" not in evidence.action.arguments_json
    assert evidence.usefulness == "followed_by_read" and evidence.steps_to_progress == 2


def test_noop_write_does_not_become_positive_feedback():
    advisor, tools, store, _, _ = fixture()
    read(advisor, tools)
    args = {"path": "app.py", "content": "initial"}
    advisor.observe(
        "write_file",
        args,
        {},
        True,
        before=advisor.before(args),
        evidence_id="noop",
        source="model",
        cost={},
    )
    assert store.list("scope-a")[0].usefulness == "unknown"


def test_permission_revoked_during_storage_lookup_does_not_return_advice():
    advisor, tools, store, state, events = fixture()
    read(advisor, tools)
    advisor.begin_turn("tasks")
    original = store.list

    def revoke(scope):
        result = original(scope)
        state["allowed"] = False
        return result

    store.list = revoke
    with pytest.raises(ToolFailure, match="AGENT_DENIED"):
        advisor.recall()
    assert not any(kind == "action_advice" for kind, _ in events)


def test_off_recall_still_checks_current_authority_without_opening_the_store():
    advisor, _, _, state, _ = fixture(mode="off")
    state["allowed"] = False
    with pytest.raises(ToolFailure, match="AGENT_DENIED"):
        advisor.recall()


def test_long_prompt_does_not_silently_exceed_the_persistent_evidence_limit(tmp_path):
    advisor, tools, _, _, events = fixture()
    store = SqliteActionExperienceStore(tmp_path / "cache.sqlite3", clock=lambda: 100)
    advisor.store = lambda: store
    advisor.begin_turn(" ".join(f"taskterm{i}" for i in range(300)))
    read(advisor, tools)
    assert len(store.list("scope-a")) == 1
    assert not any(kind == "experience_rejected" for kind, _ in events)


def test_completed_turns_accumulate_only_in_verified_mode():
    advisor, tools, store, state, _ = fixture()
    for key in ("one", "two"):
        advisor.begin_turn(key)
        read(advisor, tools, key)
        advisor.finish_turn("completed")
    (summary,) = store.list("scope-a")
    assert summary.totals.observations == 2
    state["mode"] = "off"
    advisor.store = lambda: pytest.fail("off accessed store")
    advisor.finish_turn("completed")
