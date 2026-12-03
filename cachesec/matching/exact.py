"""Exact matching against every field of the versioned host state."""

from cachesec.contracts import DecisionState
from cachesec.storage.read_decisions import ReadDecisionStore


class ExactReadMatcher:
    def __init__(self, store: ReadDecisionStore):
        self.store = store

    def matches(self, state: DecisionState) -> bool:
        return self.store.contains(state)
