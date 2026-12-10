"""Ranking is advisory; outcome proxies, unknown costs and authority stay distinct."""

import sqlite3
from dataclasses import replace

import pytest

from cachesec.contracts import ActionExperience, ExperienceContext, ToolAction
from cachesec.engine import ActionExperienceCache
from cachesec.storage.memory_action_experiences import MemoryActionExperienceStore
from cachesec.storage.sqlite_action_experiences import SqliteActionExperienceStore

READ = ToolAction("read_file", '{"path":"app.py"}')
LIST = ToolAction("list_files", "{}")
SEARCH = ToolAction("search_source", '{"query":"tasks"}')
CONTEXT = ExperienceContext("owner-repo-model", "coding-assistance", "start", "", ("term",))


def evidence(key="read", action=READ, **changes):
    return replace(
        ActionExperience(
            key,
            CONTEXT,
            action,
            "historical-source-v1",
            True,
            "unknown",
            True,
            20,
            None,
            None,
            None,
            99,
            199,
        ),
        **changes,
    )


@pytest.fixture(params=["memory", "sqlite"])
def cache(request, tmp_path):
    store = (
        MemoryActionExperienceStore(clock=lambda: 100)
        if request.param == "memory"
        else SqliteActionExperienceStore(tmp_path / "cache.sqlite3", clock=lambda: 100)
    )
    return ActionExperienceCache(store, clock=lambda: 100)


def rank(cache, context=CONTEXT, **kwargs):
    return cache.rank(context, eligible=lambda _: True, **kwargs)


def test_read_then_edit_is_not_rewarded_as_verified_utility(cache):
    cache.record(evidence(usefulness="followed_by_edit", tool_ms=100))
    cache.record(evidence("list", LIST, tool_ms=1))
    cache.record(evidence("search", SEARCH, success=False, tool_ms=0))
    result = rank(cache)
    assert [item.action for item in result] == [LIST, READ, SEARCH]
    assert "task_quality_unassessed" in result[1].reasons
    assert result[1].followed_by_edit == 1
    assert result[0].mean_model_ms is None and result[0].model_cost_observations == 0
    assert "historical_tool_failure" in result[-1].reasons


def test_current_observation_defers_action_without_prohibiting_it(cache):
    cache.record(evidence(usefulness="followed_by_edit", tool_ms=1))
    cache.record(evidence("list", LIST))
    result = rank(cache, observed=frozenset({READ}))
    assert [item.action for item in result] == [LIST, READ]
    assert result[-1].deferred and "already_observed_current_version" in result[-1].reasons
    assert [item.action for item in rank(cache)] == [READ, LIST]


def test_scope_intent_stage_current_eligibility_and_context_relevance(cache):
    cache.record(evidence())
    for field in ("scope", "intent", "stage"):
        assert rank(cache, replace(CONTEXT, **{field: "other"})) == ()
    assert cache.rank(CONTEXT, eligible=lambda _: False) == ()
    cache.record(
        evidence(
            "unrelated",
            LIST,
            context=replace(CONTEXT, task_terms=("other",)),
            usefulness="followed_by_edit",
            tool_ms=0,
        )
    )
    assert rank(cache)[0].action == READ  # Relevance before a historical success proxy.


def test_feedback_updates_do_not_duplicate_observations_or_renew_expiry(cache):
    original = evidence()
    assert cache.record(original)
    assert cache.record(replace(original, usefulness="followed_by_edit"))
    result = rank(cache)
    assert result[0].observations == 1 and result[0].followed_by_edit == 1
    assert cache.store.list(CONTEXT.scope)[0].expires_at == original.expires_at
    with pytest.raises(ValueError, match="EXPERIENCE_SCOPE_CHANGED"):
        cache.record(replace(original, context=replace(CONTEXT, scope="other")))


@pytest.mark.parametrize(
    "changes",
    [
        {"tool_ms": float("nan")},
        {"model_ms": -1},
        {"input_tokens": -1},
        {"created_at": 150},
        {"expires_at": 100000},
        {"expires_at": 99},
        {"success": False, "usefulness": "followed_by_edit"},
    ],
)
def test_invalid_or_unmeasured_evidence_is_not_fabricated(cache, changes):
    assert not cache.record(evidence(**changes))
    assert rank(cache) == ()


def test_sqlite_reopen_integrity_scope_and_atomic_write_failure(tmp_path):
    path = tmp_path / "cache.sqlite3"
    first = SqliteActionExperienceStore(path, capacity=1, clock=lambda: 100)
    first.put(evidence())
    second = SqliteActionExperienceStore(path, capacity=1, clock=lambda: 100)
    assert second.list(CONTEXT.scope) == (evidence(),)
    assert second.list("other") == ()
    with second.connection() as db:
        db.execute(
            "CREATE TRIGGER reject_experience BEFORE INSERT ON action_experiences_v1 "
            "BEGIN SELECT RAISE(ABORT, 'fixture failure'); END"
        )
    with pytest.raises(sqlite3.IntegrityError):
        second.put(evidence("new", LIST))
    assert second.list(CONTEXT.scope) == (evidence(),)
    with second.connection() as db:
        db.execute("UPDATE action_experiences_v1 SET scope='other'")
    with pytest.raises(ValueError, match="EXPERIENCE_INTEGRITY"):
        second.list("other")


def test_missing_model_cost_is_not_zero_and_only_known_measurements_are_averaged(cache):
    cache.record(evidence())
    cache.record(evidence("known", model_ms=40, input_tokens=100, output_tokens=5))
    item = rank(cache)[0]
    assert item.observations == 2 and item.model_cost_observations == 1
    assert item.mean_model_ms == 40


def test_shorter_proxy_path_does_not_override_measured_cost_without_quality_evidence(cache):
    cache.record(evidence(usefulness="followed_by_edit", steps_to_progress=4, tool_ms=1))
    cache.record(
        evidence(
            "discovery", SEARCH, usefulness="followed_by_read", steps_to_progress=1, tool_ms=100
        )
    )
    result = rank(cache)
    assert result[0].action == READ and result[0].mean_steps_to_progress == 4


def test_current_turn_cannot_become_its_own_positive_history(cache):
    current = replace(CONTEXT, turn_key="current")
    cache.record(evidence(context=current, usefulness="followed_by_edit"))
    assert rank(cache, current) == ()
    assert rank(cache, replace(current, turn_key="next"))[0].action == READ


def test_retention_is_bounded_and_expiry_does_not_become_zero_cost_evidence(cache):
    cache.store.capacity = 2
    first = evidence()
    cache.record(first)
    cache.record(evidence("list", LIST))
    cache.record(replace(first, usefulness="followed_by_edit"))
    cache.record(evidence("search", SEARCH))
    assert {item.action for item in cache.store.list(CONTEXT.scope)} == {READ, SEARCH}
    cache.clock = lambda: 200
    assert rank(cache) == ()
    assert not cache.record(replace(first, usefulness="followed_by_edit"))
