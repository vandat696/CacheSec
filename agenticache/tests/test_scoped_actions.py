"""Operation identity, selective invalidation and persistence share one contract."""

from dataclasses import replace

import pytest

from agenticache.contracts import ActionEntry, DecisionQuery, ToolAction
from agenticache.decisions import ScopedActionCache
from agenticache.storage.memory_action_decisions import MemoryActionDecisionStore
from agenticache.storage.sqlite_action_decisions import SqliteActionDecisionStore


@pytest.fixture(params=["memory", "sqlite"])
def cache(request, tmp_path):
    store = (
        MemoryActionDecisionStore(clock=lambda: 100)
        if request.param == "memory"
        else SqliteActionDecisionStore(tmp_path / "decisions.sqlite3", clock=lambda: 100)
    )
    return ScopedActionCache(store)


def query():
    return DecisionQuery(
        "read-target", "inspect-handler", "repo-a", "settings-v1", (("index.py", "hash-a"),)
    )


def entry(value):
    return ActionEntry(
        ToolAction("read_file", '{"path":"handler.py"}'),
        ScopedActionCache.dependency_digest(value),
        "executed-decision",
        99,
        199,
        schema_version=2,
        decision=value,
    )


def lookup(cache, value, namespace="owner-a"):
    return cache.lookup(namespace, value, now=100, ttl_seconds=100)


def test_only_declared_selection_dependencies_invalidate_a_decision(cache):
    value = query()
    assert lookup(cache, value).outcome == "miss"
    assert cache.record("owner-a", value, entry(value))
    # handler.py content is fetched live; this decision was selected using index.py.
    assert lookup(cache, value).outcome == "candidate"
    changed = replace(value, dependencies=(("index.py", "hash-b"),))
    assert lookup(cache, changed).reason == "dependencies_changed"
    assert lookup(cache, value, namespace="owner-b").outcome == "miss"
    for field in ("kind", "intent", "scope", "context_digest"):
        assert lookup(cache, replace(value, **{field: "different"})).outcome == "miss"


def test_candidate_metadata_and_time_cannot_bypass_verification(cache):
    value = query()
    candidate = entry(value)
    key = cache.key("owner-a", value)
    cache.store.put(key, replace(candidate, decision=replace(value, intent="other")))
    assert lookup(cache, value).reason == "decision_scope_changed"
    cache.store.put(key, replace(candidate, created_at=150))
    assert lookup(cache, value).reason == "entry_expired_or_invalid"
    cache.store.put(key, replace(candidate, expires_at=299))
    assert lookup(cache, value).reason == "entry_expired_or_invalid"
    cache.store.put(key, replace(candidate, dependency_digest="incorrect-evidence"))
    assert lookup(cache, value).reason == "dependency_evidence_invalid"
    assert not cache.record("owner-a", value, replace(candidate, schema_version=1))


def test_v2_reopens_with_dependencies_and_v1_remains_readable(tmp_path):
    path = tmp_path / "decisions.sqlite3"
    first = ScopedActionCache(SqliteActionDecisionStore(path, clock=lambda: 100))
    value = query()
    assert first.record("owner-a", value, entry(value))
    second = ScopedActionCache(SqliteActionDecisionStore(path, clock=lambda: 100))
    assert lookup(second, value).entry == entry(value)
    old_key = first.key("owner-a", replace(value, intent="old"))
    legacy = replace(entry(value), schema_version=1, decision=None)
    assert first.store.put(old_key, legacy)
    assert second.store.get(old_key) == legacy
