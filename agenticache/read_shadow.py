"""Predict read opportunities in observation mode only."""

from agenticache.contracts import CacheDecision, ReadOpportunity
from agenticache.matching.exact import ExactReadMatcher
from agenticache.storage.read_decisions import ReadDecisionStore
from agenticache.verification.read_opportunity import ReadOpportunityVerifier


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
