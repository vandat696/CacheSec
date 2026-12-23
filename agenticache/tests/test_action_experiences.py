"""Ranking is advisory; outcome proxies, unknown costs and authority stay distinct."""

import sqlite3
from dataclasses import replace

import pytest

from agenticache.contracts import ActionExperience, ExperienceContext, ToolAction
from agenticache.experience.cache import ActionExperienceCache
from agenticache.experience.file_progress import FileProgress, FileProgressTracker
from agenticache.experience.task_terms import task_terms
from agenticache.storage.memory_action_experiences import MemoryActionExperienceStore
from agenticache.storage.sqlite_action_experiences import SqliteActionExperienceStore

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
    return ActionExperienceCache(store, clock=lambda: 100, ttl_seconds=86400)


def rank(cache, context=CONTEXT, **kwargs):
    return cache.rank(context, eligible=lambda _: True, **kwargs)


@pytest.mark.parametrize("seconds", [0, -1, float("nan"), float("inf")])
def test_invalid_retention_cannot_silently_disable_expiry(seconds):
    with pytest.raises(ValueError, match="INVALID_EXPERIENCE_TTL"):
        ActionExperienceCache(MemoryActionExperienceStore(), clock=lambda: 100, ttl_seconds=seconds)


def test_long_lived_evidence_remains_bounded_and_respects_explicit_expiry(cache):
    history = ActionExperienceCache(cache.store, clock=lambda: 100)
    history.store.capacity = 2
    first = history.observe(
        evidence_id="read", context=CONTEXT, action=READ, source_digest="v1", success=True
    )
    assert first is not None and first.expires_at is None
    assert history.record(evidence("temporary", LIST))
    assert rank(cache)[0].action == LIST  # A finite policy rejects unbounded evidence.
    history.clock = history.store.clock = lambda: 100 + 365 * 86400
    assert [item.action for item in rank(history)] == [READ]
    assert history.feedback(first, usefulness="followed_by_edit", steps_to_progress=1)
    assert history.record(replace(first, evidence_id="second", action=LIST))
    assert history.record(replace(first, evidence_id="third", action=SEARCH))
    assert {item.action for item in rank(history)} == {LIST, SEARCH}


def test_recency_breaks_ties_without_promoting_a_recent_failure(cache):
    assert cache.record(evidence("older", LIST, created_at=90))
    assert cache.record(evidence("newer", READ, created_at=95))
    assert cache.record(evidence("failed", SEARCH, created_at=99, success=False))
    assert [item.action for item in rank(cache)] == [READ, LIST, SEARCH]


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


def test_file_associations_require_matching_source_and_are_consumed_once():
    tracker = FileProgressTracker()
    discovery = evidence("discovery", LIST)
    tracker.remember_discovery(discovery, frozenset({"app.py"}), 1)
    assert tracker.after_read("other.py", discovery.source_digest, 2) is None
    assert tracker.after_read("app.py", "changed", 3) is None
    assert tracker.after_read("app.py", discovery.source_digest, 4) == FileProgress(
        discovery, "followed_by_read", 3
    )
    assert tracker.after_read("app.py", discovery.source_digest, 5) is None

    read = evidence()
    tracker.remember_read(read, "app.py", "v1", 6)
    assert tracker.after_write("app.py", "v2", lambda: "v3", 7) is None
    tracker.remember_read(read, "app.py", "v3", 8)
    assert tracker.after_write("app.py", "v3", lambda: "v4", 10) == FileProgress(
        read, "followed_by_edit", 2
    )
    assert tracker.after_write("app.py", "v3", lambda: "v4", 11) is None


def test_observation_and_feedback_keep_the_original_expiry_across_turns(cache):
    now = 100
    history = ActionExperienceCache(cache.store, clock=lambda: now, ttl_seconds=10)
    first = replace(CONTEXT, turn_key="one", task_terms=task_terms("Sửa Tasks tasks"))
    second = replace(first, turn_key="two", task_terms=task_terms("TASKS sửa"))
    observed = history.observe(
        evidence_id="one-read", context=first, action=READ, source_digest="v1", success=True
    )
    assert observed is not None
    assert observed.usefulness == "unknown" and observed.model_ms is None
    assert not observed.full_result_visible
    assert rank(history, first) == ()
    now = 106
    updated = history.feedback(observed, usefulness="followed_by_edit", steps_to_progress=2)
    assert updated == replace(observed, usefulness="followed_by_edit", steps_to_progress=2)
    (choice,) = rank(history, second)
    assert choice.task_similarity == 1 and choice.observations == 1
    assert choice.followed_by_edit == 1 and choice.mean_steps_to_progress == 2
    now = 110
    assert rank(history, second) == ()
    assert history.feedback(observed, usefulness="followed_by_edit", steps_to_progress=2) is None


def test_failed_observation_cannot_be_promoted_by_feedback(cache):
    failed = cache.observe(
        evidence_id="failure", context=CONTEXT, action=LIST, source_digest="v1", success=False
    )
    assert failed is not None
    assert cache.feedback(failed, usefulness="followed_by_read", steps_to_progress=1) is None
    (choice,) = rank(cache)
    assert choice.failures == 1 and choice.followed_by_read == 0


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
            "CREATE TRIGGER reject_experience BEFORE INSERT ON action_experiences_v3 "
            "BEGIN SELECT RAISE(ABORT, 'fixture failure'); END"
        )
    with pytest.raises(sqlite3.IntegrityError):
        second.put(evidence("new", LIST))
    assert second.list(CONTEXT.scope) == (evidence(),)
    with second.connection() as db:
        db.execute("UPDATE action_experiences_v3 SET scope='other'")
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


def test_completed_history_is_compact_weighted_and_isolated(cache):
    history = ActionExperienceCache(cache.store, clock=lambda: 100)
    for i in range(105):
        ctx = replace(CONTEXT, turn_key=str(i), task_terms=(str(i),))
        sample = history.observe(
            evidence_id=str(i),
            context=ctx,
            action=READ,
            source_digest="v1",
            success=i != 0,
            model_ms=30 if i == 0 else None,
            tool_ms=i,
            input_tokens=0 if i else None,
        )
        assert sample
        if i == 1:
            assert history.feedback(sample, usefulness="followed_by_edit", steps_to_progress=2)
        if i:
            assert rank(history, ctx)[0].observations == i
        history.finish_turn(ctx)
        history.finish_turn(ctx)
    if isinstance(history.store, SqliteActionExperienceStore):
        history.store = SqliteActionExperienceStore(history.store.database, clock=lambda: 100)
    (group,) = history.store.list(CONTEXT.scope)
    assert group.totals.input_count == 104 and group.totals.input_sum == 0
    (result,) = rank(history)
    assert result.observations == 105 and result.failures == 1
    assert result.mean_tool_ms == 52 and result.mean_model_ms == 30
    assert result.model_cost_observations == 1
    assert result.followed_by_edit == 1 and result.mean_steps_to_progress == 2
    assert result.evidence_ids == ("102", "103", "104")
    assert history.feedback(sample, usefulness="followed_by_edit", steps_to_progress=1) is None
    next_ctx = replace(CONTEXT, turn_key="next")
    for key, source, focus in [("a", "v2", ""), ("b", "v1", "other")]:
        assert history.observe(
            evidence_id=key,
            context=replace(next_ctx, focus=focus),
            action=READ,
            source_digest=source,
            success=True,
        )
    history.finish_turn(next_ctx)
    assert len(history.store.list(CONTEXT.scope)) == 3


def test_open_turn_and_expiring_records_remain_independent(cache):
    history = ActionExperienceCache(cache.store, clock=lambda: 100)
    ctx = replace(CONTEXT, turn_key="open")
    other = replace(ctx, turn_key="other")
    for key, context in [("a", ctx), ("b", other)]:
        assert history.record(evidence(key, context=context, expires_at=None))
    assert history.record(evidence("c", context=other))
    history.finish_turn(other)
    assert rank(history, ctx)[0].observations == 2
    assert len(history.store.list(ctx.scope)) == 3
    assert rank(cache)[0].observations == 1


def test_same_focus_transition_breaks_cost_tie(cache):
    ctx = replace(CONTEXT, stage="after_read", focus="other.py")
    assert cache.record(evidence("a", READ, context=ctx))
    assert cache.record(evidence("b", LIST, context=replace(ctx, focus="x.py"), tool_ms=1))
    first = rank(cache, ctx)[0]
    assert first.action == READ and "historical_same_focus" in first.reasons


def test_full_default_cache_preserves_capacity_and_evicts_oldest_group(cache):
    history = ActionExperienceCache(cache.store, clock=lambda: 100)
    ctx = replace(CONTEXT, turn_key="first")
    for i in range(100):
        action = ToolAction("read_file", '{"path":"file-%d.py"}' % i)
        assert history.observe(
            evidence_id=str(i), context=ctx, action=action, source_digest="v1", success=True
        )
    history.finish_turn(ctx)
    stored = history.store.list(ctx.scope)
    assert len(stored) == 100 and all(r.totals.observations == 1 for r in stored)
    next_ctx = replace(ctx, turn_key="next")
    assert len(rank(history, next_ctx)) == 5
    assert rank(history, replace(next_ctx, scope="foreign")) == ()
    assert history.observe(
        evidence_id="101", context=next_ctx, action=LIST, source_digest="v1", success=True
    )
    history.finish_turn(next_ctx)
    ids = {r.evidence_id for r in history.store.list(ctx.scope)}
    assert len(ids) == 100 and "0" not in ids and "101" in ids
