"""Host-neutral prototype observations; caller metadata is not execution authority."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DecisionState:
    scope: str
    repository: str
    snapshot: str
    intent: str
    tool_contract: str
    symbol: str


@dataclass(frozen=True)
class ReadOpportunity:
    state: DecisionState
    matches: tuple[str, ...]
    observed: frozenset[str]
    permitted: frozenset[str]

    def target(self) -> str | None:
        if len(self.matches) != 1:
            return None
        path = self.matches[0]
        return path if path in self.permitted and path not in self.observed else None
