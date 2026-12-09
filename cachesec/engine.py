"""Coordinate exact lookup, read preconditions and a shadow decision.

The engine never executes tools. A candidate is not an authorized cache hit.
"""

from cachesec.contracts import ActionEntry, ActionKey, CacheDecision, ReadOpportunity
from cachesec.matching.exact import ExactReadMatcher
from cachesec.storage.action_decisions import ActionDecisionStore
from cachesec.storage.read_decisions import ReadDecisionStore
from cachesec.verification.read_opportunity import ReadOpportunityVerifier


class CacheEngine:
    def __init__(self, store: ReadDecisionStore):
        self.store = store
        self.matcher = ExactReadMatcher(store)
        self.verifier = ReadOpportunityVerifier()

    def lookup(self, opportunity: ReadOpportunity) -> CacheDecision:
        target = self.verifier.target(opportunity)
        if target is None:
            return CacheDecision("rejected", None)
        if not self.matcher.matches(opportunity.state):
            return CacheDecision("miss", None)
        return CacheDecision("candidate", target)

    def predict(self, opportunity: ReadOpportunity) -> str | None:
        return self.lookup(opportunity).target

    def record(self, opportunity: ReadOpportunity, successful_read: str) -> None:
        target = self.verifier.target(opportunity)
        if target is not None and successful_read == target:
            self.store.record(opportunity.state)


class ExactActionCache:
    """Candidates only: the trusted host owns admission and verification at use."""

    def __init__(self, store: ActionDecisionStore):
        self.store = store

    def lookup(self, key: ActionKey) -> ActionEntry | None:
        return self.store.get(key)

    def record(self, key: ActionKey, entry: ActionEntry) -> bool:
        return self.store.put(key, entry)
