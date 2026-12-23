"""Bounded execution evidence. Updating feedback preserves its evidence ID."""

import time
from collections import OrderedDict

from agenticache.contracts import ActionExperience
from agenticache.experience.consolidation import completed_groups


class MemoryActionExperienceStore:
    def __init__(self, capacity=100, *, clock=time.time):
        if not 1 <= capacity <= 100:
            raise ValueError("INVALID_EXPERIENCE_CAPACITY")
        self.capacity, self.clock = capacity, clock
        self.entries: OrderedDict[str, ActionExperience] = OrderedDict()

    def put(self, evidence: ActionExperience, *, update_only: bool = False) -> bool:
        now = self.clock()
        if not evidence.unexpired(now):
            return False
        expired = [key for key, value in self.entries.items() if not value.unexpired(now)]
        for key in expired:
            del self.entries[key]
        previous = self.entries.get(evidence.evidence_id)
        if previous and previous.context.scope != evidence.context.scope:
            raise ValueError("EXPERIENCE_SCOPE_CHANGED")
        if (update_only and not previous) or (previous and previous.totals):
            return False
        self.entries[evidence.evidence_id] = evidence
        self.entries.move_to_end(evidence.evidence_id)
        while len(self.entries) > self.capacity:
            self.entries.popitem(last=False)
        return True

    def consolidate(self, scope: str, turn_key: str) -> None:
        for ids, summary in completed_groups(self.list(scope), turn_key):
            for key in ids:
                del self.entries[key]
            self.entries[summary.evidence_id] = summary

    def list(self, scope: str) -> tuple[ActionExperience, ...]:
        now = self.clock()
        return tuple(
            value
            for value in self.entries.values()
            if value.context.scope == scope and value.unexpired(now)
        )
