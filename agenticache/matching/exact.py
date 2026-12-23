"""Exact matching against every field of the versioned host state."""

from agenticache.contracts import DecisionState
from agenticache.storage.read_decisions import ReadDecisionStore


class ExactReadMatcher:
    def __init__(self, store: ReadDecisionStore):
        self.store = store

    def matches(self, state: DecisionState) -> bool:
        return self.store.contains(state)
