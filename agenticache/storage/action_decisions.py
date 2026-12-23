"""Storage port for versioned, host-admitted tool decisions."""

from typing import Protocol

from agenticache.contracts import ActionEntry, ActionKey


class ActionDecisionStore(Protocol):
    def get(self, key: ActionKey) -> ActionEntry | None: ...

    def put(self, key: ActionKey, entry: ActionEntry) -> bool: ...

    def count(self, namespace: str) -> int: ...
