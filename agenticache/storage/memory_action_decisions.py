"""Bounded process-local LRU entries, sharing the durable adapter's expiry contract."""

import time
from collections import OrderedDict

from agenticache.contracts import ActionEntry, ActionKey


class MemoryActionDecisionStore:
    def __init__(self, capacity: int = 100, *, clock=time.time):
        if not 1 <= capacity <= 100:
            raise ValueError("Invalid action store capacity")
        self.capacity = capacity
        self.clock = clock
        self._entries: OrderedDict[ActionKey, ActionEntry] = OrderedDict()

    def get(self, key: ActionKey) -> ActionEntry | None:
        entry = self._entries.get(key)
        if entry and entry.expires_at <= self.clock():
            del self._entries[key]
            return None
        if entry:
            self._entries.move_to_end(key)
        return entry

    def put(self, key: ActionKey, entry: ActionEntry) -> bool:
        if entry.schema_version not in (1, 2) or entry.expires_at <= self.clock():
            return False
        self._entries[key] = entry
        self._entries.move_to_end(key)
        while len(self._entries) > self.capacity:
            self._entries.popitem(last=False)
        return True

    def count(self, namespace: str) -> int:
        return sum(
            key.namespace == namespace and entry.expires_at > self.clock()
            for key, entry in self._entries.items()
        )
