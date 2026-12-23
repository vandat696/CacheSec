"""Bounded, expiring execution evidence. Updating feedback preserves its evidence ID."""

import time
from collections import OrderedDict

from agenticache.contracts import ActionExperience


class MemoryActionExperienceStore:
    def __init__(self, capacity=100, *, clock=time.time):
        if not 1 <= capacity <= 100:
            raise ValueError("INVALID_EXPERIENCE_CAPACITY")
        self.capacity, self.clock = capacity, clock
        self.entries: OrderedDict[str, ActionExperience] = OrderedDict()

    def put(self, evidence: ActionExperience) -> bool:
        if evidence.expires_at <= self.clock():
            return False
        self.entries = OrderedDict(
            (key, value) for key, value in self.entries.items() if value.expires_at > self.clock()
        )
        previous = self.entries.get(evidence.evidence_id)
        if previous and previous.context.scope != evidence.context.scope:
            raise ValueError("EXPERIENCE_SCOPE_CHANGED")
        self.entries[evidence.evidence_id] = evidence
        self.entries.move_to_end(evidence.evidence_id)
        while len(self.entries) > self.capacity:
            self.entries.popitem(last=False)
        return True

    def list(self, scope: str) -> tuple[ActionExperience, ...]:
        return tuple(
            value
            for value in self.entries.values()
            if value.context.scope == scope and value.expires_at > self.clock()
        )
