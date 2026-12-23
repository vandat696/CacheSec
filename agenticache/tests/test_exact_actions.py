from dataclasses import replace

import pytest

from agenticache.contracts import ActionEntry, ActionKey, ToolAction
from agenticache.decisions import ExactActionCache
from agenticache.storage.memory_action_decisions import MemoryActionDecisionStore
from agenticache.storage.sqlite_action_decisions import SqliteActionDecisionStore


@pytest.fixture(params=["memory", "sqlite"])
def store(request, tmp_path):
    def clock():
        return 1000

    if request.param == "memory":
        return MemoryActionDecisionStore(capacity=2, clock=clock)
    return SqliteActionDecisionStore(
        tmp_path / "cache.sqlite3", capacity=2, clock=clock
    )


def entry(path="a.py", **changes):
    return replace(
        ActionEntry(
            ToolAction("read_file", '{"path":"' + path + '"}'),
            "source-v1",
            "decision-a",
            990,
            1010,
        ),
        **changes,
    )


def test_entries_are_scope_partitioned_and_lru_is_bounded(store):
    cache = ExactActionCache(store)
    a, b, c = [ActionKey("scope", value) for value in ("a", "b", "c")]
    assert cache.record(a, entry())
    assert cache.lookup(a) == entry()
    assert cache.lookup(ActionKey("other-repo", "a")) is None
    assert cache.lookup(ActionKey("scope", "other-input")) is None
    cache.record(b, entry("b.py"))
    assert cache.lookup(a)
    cache.record(c, entry("c.py"))
    assert cache.lookup(b) is None
    assert cache.lookup(a) and cache.lookup(c)
    assert store.count("scope") == 2
    assert store.count("other-repo") == 0


def test_expiry_and_replacement_have_the_same_adapter_contract(store):
    key = ActionKey("scope", "input")
    assert not store.put(key, entry(expires_at=999))
    assert store.get(key) is None
    store.put(key, entry())
    store.put(key, entry("new.py"))
    assert store.get(key).action == entry("new.py").action
    store.clock = lambda: 1010
    assert store.count("scope") == 0
    assert store.get(key) is None


def test_sqlite_reopen_retains_evidence_without_source_or_credentials(tmp_path):
    path = tmp_path / "cache.sqlite3"
    first = SqliteActionDecisionStore(path, clock=lambda: 1000)
    key = ActionKey("scope", "input")
    first.put(key, entry())
    second = SqliteActionDecisionStore(path, clock=lambda: 1001)
    assert second.get(key) == entry()
    assert second.count("scope") == 1


def test_sqlite_integrity_failure_is_not_a_hit(tmp_path):
    store = SqliteActionDecisionStore(tmp_path / "cache.sqlite3", clock=lambda: 1000)
    key = ActionKey("scope", "input")
    store.put(key, entry())
    with store.connection() as db:
        db.execute("UPDATE action_entries_v1 SET payload='{}'")
    with pytest.raises(ValueError, match="CACHE_ENTRY_INTEGRITY"):
        store.get(key)


def test_sqlite_write_failure_rolls_back_instead_of_evicting_valid_entries(tmp_path):
    import sqlite3

    store = SqliteActionDecisionStore(
        tmp_path / "cache.sqlite3", capacity=1, clock=lambda: 1000
    )
    key = ActionKey("scope", "a")
    store.put(key, entry())
    with store.connection() as db:
        db.execute(
            "CREATE TRIGGER reject_insert BEFORE INSERT ON action_entries_v1 "
            "BEGIN SELECT RAISE(ABORT, 'fixture failure'); END"
        )
    with pytest.raises(sqlite3.IntegrityError):
        store.put(ActionKey("scope", "b"), entry("b.py"))
    assert store.get(key) == entry()
    assert store.count("scope") == 1


def test_sqlite_checksum_binds_the_row_to_its_namespace_and_request(tmp_path):
    store = SqliteActionDecisionStore(tmp_path / "cache.sqlite3", clock=lambda: 1000)
    key = ActionKey("scope", "input")
    store.put(key, entry())
    with store.connection() as db:
        db.execute("UPDATE action_entries_v1 SET namespace='other-scope'")
    with pytest.raises(ValueError, match="CACHE_ENTRY_INTEGRITY"):
        store.get(ActionKey("other-scope", key.request_digest))
