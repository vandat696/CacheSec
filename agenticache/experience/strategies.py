"""Compact, source-free strategy statistics for a single trusted sharing domain."""

from dataclasses import dataclass
from uuid import uuid4

from agenticache.contracts import ExperienceContext, ToolAction
from agenticache.experience.cache import ActionExperienceCache
from agenticache.experience.consolidation import totals

# A strategy is an internal label, never a tool invocation or historical arguments.
SEARCH_SYMBOL = ToolAction("search_symbol_then_read", "{}")
READ_MATCH = ToolAction("read_unique_search_match", "{}")
GOALS = {"modify_symbol", "inspect_symbol", "test_symbol"}
WORKFLOWS = {
    **{key: ("start", SEARCH_SYMBOL) for key in GOALS},
    **{key: ("after_search", READ_MATCH) for key in ("modify", "inspect", "test")},
}


@dataclass(frozen=True)
class Support:
    observations: int
    misses: int

    @property
    def utility(self) -> float:
        # One point for progress, -1 for a miss. Shrink sparse evidence toward
        # zero and reserve 1/4 point for delivery. Not a token or quality estimate.
        return (self.observations - 2 * self.misses) / (self.observations + 2) - 0.25


def record_strategy(
    cache: ActionExperienceCache, domain: str, project: str, goal: str, progressed: bool
):
    if not domain or not project or goal not in WORKFLOWS:
        return
    turn = uuid4().hex
    stage, pattern = WORKFLOWS[goal]
    context = ExperienceContext(domain, goal, stage, turn_key=turn)
    if cache.observe(
        evidence_id=uuid4().hex,
        context=context,
        action=pattern,
        source_digest=project,
        success=progressed,
    ):
        cache.finish_turn(context)


def strategy_support(cache: ActionExperienceCache, domain: str, goal: str) -> Support | None:
    if not domain or goal not in WORKFLOWS:
        return None
    stage, pattern = WORKFLOWS[goal]
    records = [
        item
        for item in cache.store.list(domain)
        if item.totals
        and item.context.stage == stage
        and item.context.intent == goal
        and item.action == pattern
        and item.source_digest
        and item.unexpired(cache.clock())
    ]
    contributors = {
        item.source_digest for item in records if item.totals.observations > item.totals.failures
    }
    if len(contributors) < 2:
        return None
    stats = totals(records)
    support = Support(stats.observations, stats.failures)
    return support if support.utility > 0 else None
