"""Per-phase cache accounting; bypass is separate from successful tool execution."""

from collections import Counter


class CacheObservation:
    def __init__(self):
        self.reasons = Counter()
        self.timings = Counter()
        self.completed = set()
        self.cached_tools_succeeded = self.cached_tools_failed = 0

    def request(self, reason, timings):
        self.reasons[reason] += 1
        self.timings.update(timings)

    def tool(self, decision_id, source, success, duration_ms):
        if decision_id in self.completed:
            return False
        self.completed.add(decision_id)
        self.timings["tool_ms"] += duration_ms
        if source == "cache":
            if success:
                self.cached_tools_succeeded += 1
            else:
                self.cached_tools_failed += 1
        return True

    def summary(self):
        return {
            "cached_tools_succeeded": self.cached_tools_succeeded,
            "cached_tools_failed": self.cached_tools_failed,
            "cache_reasons": dict(self.reasons),
            "timings_ms": {key: round(value, 3) for key, value in self.timings.items()},
        }
