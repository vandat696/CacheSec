"""Host-neutral prototype observations; caller metadata is not execution authority."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class CacheDecision:
    outcome: Literal["candidate", "miss", "rejected"]
    target: str | None


@dataclass(frozen=True)
class ActionKey:
    """Exact decision input, partitioned by a binding authenticated by the host."""

    namespace: str
    request_digest: str


@dataclass(frozen=True)
class ToolAction:
    """A tool decision, never its output, approval, or test verdict."""

    name: str
    arguments_json: str


@dataclass(frozen=True)
class ActionEntry:
    """Versioned evidence for one decision; current authority is always checked by the host."""

    action: ToolAction
    dependency_digest: str
    evidence_id: str
    created_at: float
    expires_at: float
    schema_version: int = 1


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
