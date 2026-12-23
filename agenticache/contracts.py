"""Host-neutral prototype observations; caller metadata is not execution authority."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class CacheDecision:
    outcome: Literal["candidate", "miss", "rejected"]
    target: str | None


@dataclass(frozen=True)
class ActionKey:
    """Decision fingerprint, partitioned by a binding authenticated by the host."""

    namespace: str
    request_digest: str


@dataclass(frozen=True)
class ToolAction:
    """A tool decision, never its output, approval, or test verdict."""

    name: str
    arguments_json: str


@dataclass(frozen=True)
class DecisionQuery:
    """A host-defined operation, not a semantic classification of arbitrary prompts.

    Dependencies contain only evidence used to select the action. Tool results are
    always fetched live. The host must authenticate scope and supply complete evidence.
    """

    kind: str
    intent: str
    scope: str
    context_digest: str
    dependencies: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class ActionEntry:
    """Versioned evidence for one decision; current authority is always checked by the host."""

    action: ToolAction
    dependency_digest: str
    evidence_id: str
    created_at: float
    expires_at: float
    schema_version: int = 1
    decision: DecisionQuery | None = None


@dataclass(frozen=True)
class ActionLookup:
    outcome: Literal["candidate", "miss", "rejected"]
    reason: str
    entry: ActionEntry | None = None


@dataclass(frozen=True)
class ExperienceContext:
    """Observable workflow state; task_terms are lexical fingerprints, not intent proof."""

    scope: str
    intent: str
    stage: str
    focus: str = ""
    task_terms: tuple[str, ...] = ()
    turn_key: str = ""


@dataclass(frozen=True)
class ExperienceTotals:
    observations: int
    failures: int
    edits: int
    reads: int
    tool_sum: float
    tool_count: int
    model_sum: float
    model_count: int
    steps_sum: int
    steps_count: int
    input_sum: int
    input_count: int
    output_sum: int
    output_count: int
    recent_ids: tuple[str, ...]


@dataclass(frozen=True)
class ActionExperience:
    """Historical evidence, never current source, a quality verdict or execution authority."""

    evidence_id: str
    context: ExperienceContext
    action: ToolAction
    source_digest: str
    success: bool
    usefulness: Literal["unknown", "followed_by_read", "followed_by_edit"]
    full_result_visible: bool
    tool_ms: float | None
    model_ms: float | None
    input_tokens: int | None
    output_tokens: int | None
    created_at: float
    expires_at: float | None
    steps_to_progress: int | None = None

    totals: ExperienceTotals | None = None

    def unexpired(self, now: float) -> bool:
        return self.expires_at is None or now < self.expires_at


@dataclass(frozen=True)
class RankedAction:
    action: ToolAction
    observations: int
    failures: int
    followed_by_edit: int
    followed_by_read: int
    task_similarity: float
    focus_match: bool
    mean_tool_ms: float | None
    mean_model_ms: float | None
    model_cost_observations: int
    mean_steps_to_progress: float | None
    deferred: bool
    reasons: tuple[str, ...]
    evidence_ids: tuple[str, ...]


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
        from agenticache.verification.read_opportunity import ReadOpportunityVerifier

        return ReadOpportunityVerifier().target(self)
