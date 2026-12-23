import sqlite3

import pytest

from agenticache.contracts import DecisionState, ReadOpportunity
from agenticache.read_shadow import CacheEngine
from agenticache.storage.sqlite_read_decisions import SqliteReadDecisionStore


class MemoryStore:
    def __init__(self):
        self.states = set()

    def record(self, state):
        self.states.add(state)

    def contains(self, state):
        return state in self.states


@pytest.mark.parametrize("storage", ["memory", "sqlite"])
def test_adapters_preserve_exact_matching_and_reopen(storage, tmp_path):
    state = DecisionState("owner", "repo", "hash", "inspect", "read-v1", "symbol")
    opportunity = ReadOpportunity(state, ("source.py",), frozenset(), frozenset({"source.py"}))
    path = tmp_path / "experience.sqlite"
    store = MemoryStore() if storage == "memory" else SqliteReadDecisionStore(path)
    memory = CacheEngine(store)
    assert memory.predict(opportunity) is None
    memory.record(opportunity, "wrong.py")
    assert memory.predict(opportunity) is None
    memory.record(opportunity, "source.py")
    if storage == "sqlite":
        memory = CacheEngine(SqliteReadDecisionStore(path))
        with sqlite3.connect(path) as db:
            assert db.execute("SELECT COUNT(*) FROM read_unique_v1").fetchone() == (1,)
    assert memory.predict(opportunity) == "source.py"


def test_storage_failure_is_not_a_hit_or_silent_success():
    class BrokenStore:
        def record(self, state):
            raise OSError("unavailable")

        def contains(self, state):
            raise OSError("unavailable")

    opportunity = ReadOpportunity(
        DecisionState("owner", "repo", "hash", "inspect", "read-v1", "symbol"),
        ("source.py",),
        frozenset(),
        frozenset({"source.py"}),
    )
    memory = CacheEngine(BrokenStore())
    with pytest.raises(OSError):
        memory.predict(opportunity)
    with pytest.raises(OSError):
        memory.record(opportunity, "source.py")


def test_lookup_rejects_invalid_observations_before_matching():
    class UnavailableStore:
        def contains(self, state):
            raise AssertionError("Invalid observation reached storage")

        def record(self, state):
            raise AssertionError("Invalid observation was admitted")

    opportunity = ReadOpportunity(
        DecisionState("owner", "repo", "hash", "inspect", "read-v1", "symbol"),
        ("source.py",),
        frozenset(),
        frozenset(),
    )
    memory = CacheEngine(UnavailableStore())
    assert memory.lookup(opportunity).outcome == "rejected"
    assert memory.predict(opportunity) is None
    memory.record(opportunity, "source.py")
