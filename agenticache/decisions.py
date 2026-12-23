"""Exact and scoped decision candidates. The host alone may authorize execution."""

import hashlib
import json
import math
from dataclasses import asdict

from agenticache.contracts import ActionEntry, ActionKey, ActionLookup, DecisionQuery
from agenticache.storage.action_decisions import ActionDecisionStore


class ExactActionCache:
    """Candidates only: the trusted host owns admission and verification at use."""

    def __init__(self, store: ActionDecisionStore):
        self.store = store

    def lookup(self, key: ActionKey) -> ActionEntry | None:
        return self.store.get(key)

    def record(self, key: ActionKey, entry: ActionEntry) -> bool:
        return self.store.put(key, entry)


class ScopedActionCache:
    """Match a bounded operation and verify its evidence, without executing it.

    Neither a query nor a candidate grants permission. Current authority, valid
    action grammar and the authenticity/completeness of evidence belong to the host.
    """

    def __init__(self, store: ActionDecisionStore):
        self.store = store

    @staticmethod
    def key(namespace: str, query: DecisionQuery) -> ActionKey:
        value = asdict(query)
        del value["dependencies"]  # Locate stale candidates so rejection is observable.
        payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
        return ActionKey(namespace, "decision-v2:" + hashlib.sha256(payload.encode()).hexdigest())

    @staticmethod
    def dependency_digest(query: DecisionQuery) -> str:
        payload = json.dumps(query.dependencies, separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(payload.encode()).hexdigest()

    def lookup(
        self, namespace: str, query: DecisionQuery, *, now: float, ttl_seconds: float
    ) -> ActionLookup:
        entry = self.store.get(self.key(namespace, query))
        if entry is None:
            return ActionLookup("miss", "no_scoped_entry")
        if entry.schema_version != 2 or entry.decision is None:
            return ActionLookup("rejected", "entry_version_changed")
        recorded = entry.decision
        if self.key(namespace, recorded) != self.key(namespace, query):
            return ActionLookup("rejected", "decision_scope_changed")
        if recorded.dependencies != query.dependencies:
            return ActionLookup("rejected", "dependencies_changed")
        if entry.dependency_digest != self.dependency_digest(recorded):
            return ActionLookup("rejected", "dependency_evidence_invalid")
        if (
            not all(math.isfinite(t) for t in (now, entry.created_at, entry.expires_at))
            or not entry.created_at <= now < entry.expires_at
            or not 0 < entry.expires_at - entry.created_at <= ttl_seconds
        ):
            return ActionLookup("rejected", "entry_expired_or_invalid")
        return ActionLookup("candidate", "scoped_candidate", entry)

    def record(self, namespace: str, query: DecisionQuery, entry: ActionEntry) -> bool:
        if (
            entry.schema_version != 2
            or entry.decision != query
            or entry.dependency_digest != self.dependency_digest(query)
        ):
            return False
        return self.store.put(self.key(namespace, query), entry)
