from cachesec.contracts import ActionKey, ToolAction
from cachesec.engine import ExactActionCache
from cachesec.storage.memory_action_decisions import MemoryActionDecisionStore


def test_exact_action_candidates_are_partitioned_and_capacity_is_bounded():
    store = MemoryActionDecisionStore(capacity=1)
    cache = ExactActionCache(store)
    key = ActionKey("trusted-principal-source-config-a", "request-a")
    action = ToolAction("read_file", '{"path":"a.py"}')
    assert cache.record(key, action) is True
    assert cache.lookup(key) == action
    assert cache.lookup(ActionKey("different-scope", "request-a")) is None
    assert cache.lookup(ActionKey(key.namespace, "different-request")) is None
    cache.record(key, ToolAction("read_file", '{"path":"b.py"}'))
    assert cache.lookup(key) == ToolAction("read_file", '{"path":"b.py"}')
    assert cache.record(ActionKey(key.namespace, "request-b"), action) is False
    assert cache.lookup(ActionKey(key.namespace, "request-b")) is None
