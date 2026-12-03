"""Exact experience matching, independent of storage and host execution."""

from typing import Protocol

from cachesec.contracts import DecisionState, ReadOpportunity


class ReadDecisionStore(Protocol):
    """Successful writes are durable. Storage errors propagate to the caller."""

    def record(self, state: DecisionState) -> None: ...

    def contains(self, state: DecisionState) -> bool: ...


class ActionMemory:
    """Predict a unique unread target; the host still owns authority and execution."""

    def __init__(self, store: ReadDecisionStore):
        self.store = store

    def record(self, opportunity: ReadOpportunity, successful_read: str) -> None:
        if successful_read == opportunity.target():
            self.store.record(opportunity.state)

    def predict(self, opportunity: ReadOpportunity) -> str | None:
        target = opportunity.target()
        if target is None:
            return None
        return target if self.store.contains(opportunity.state) else None
