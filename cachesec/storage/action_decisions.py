"""Storage port for host-admitted, exact tool decisions."""

from typing import Protocol

from cachesec.contracts import ActionKey, ToolAction


class ActionDecisionStore(Protocol):
    def get(self, key: ActionKey) -> ToolAction | None: ...

    def put(self, key: ActionKey, action: ToolAction) -> bool: ...
