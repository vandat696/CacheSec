"""Storage port owned by the read-decision engine."""

from typing import Protocol

from agenticache.contracts import DecisionState


class ReadDecisionStore(Protocol):
    """Successful writes are durable; failures propagate to the caller."""

    def record(self, state: DecisionState) -> None: ...

    def contains(self, state: DecisionState) -> bool: ...
