"""Host-neutral prototype observations; caller metadata is not execution authority."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class CacheDecision:
    outcome: Literal["candidate", "miss", "rejected"]
    target: str | None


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
        from cachesec.verification.read_opportunity import ReadOpportunityVerifier

        return ReadOpportunityVerifier().target(self)
