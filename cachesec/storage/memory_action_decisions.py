"""Bounded process-local decisions; no persistence or sharing implied."""

from cachesec.contracts import ActionKey, ToolAction


class MemoryActionDecisionStore:
    def __init__(self, capacity: int = 100):
        if not 1 <= capacity <= 100:
            raise ValueError("Invalid action store capacity")
        self.capacity = capacity
        self._entries: dict[ActionKey, ToolAction] = {}

    def get(self, key: ActionKey) -> ToolAction | None:
        return self._entries.get(key)

    def put(self, key: ActionKey, action: ToolAction) -> bool:
        if key in self._entries or len(self._entries) < self.capacity:
            self._entries[key] = action
            return True
        return False

