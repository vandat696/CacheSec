"""Record execution history and return advisory actions for a verified scope."""

import math
from collections.abc import Callable
from dataclasses import replace
from typing import Literal

from agenticache.contracts import (
    ActionExperience,
    ExperienceContext,
    RankedAction,
    ToolAction,
)
from agenticache.matching.experience import rank_experiences
from agenticache.storage.action_experiences import ActionExperienceStore

DEFAULT_TTL_SECONDS = 86400


class ActionExperienceCache:
    """Learn execution evidence and rank suggestions. Never bypass a model or execute tools."""

    def __init__(
        self,
        store: ActionExperienceStore,
        *,
        clock: Callable[[], float],
        ttl_seconds: float = DEFAULT_TTL_SECONDS,
    ):
        self.store, self.clock, self.ttl_seconds = store, clock, ttl_seconds

    def observe(
        self,
        *,
        evidence_id: str,
        context: ExperienceContext,
        action: ToolAction,
        source_digest: str,
        success: bool,
        tool_ms: float | None = None,
        model_ms: float | None = None,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
    ) -> ActionExperience | None:
        """The host admits the action. Its success alone says nothing about task quality."""
        now = self.clock()
        evidence = ActionExperience(
            evidence_id=evidence_id,
            context=context,
            action=action,
            source_digest=source_digest,
            success=success,
            usefulness="unknown",
            full_result_visible=False,
            tool_ms=tool_ms,
            model_ms=model_ms,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            created_at=now,
            expires_at=now + self.ttl_seconds,
        )
        return evidence if self.record(evidence) else None

    def feedback(
        self,
        evidence: ActionExperience,
        *,
        usefulness: Literal["followed_by_read", "followed_by_edit"],
        steps_to_progress: int,
    ) -> ActionExperience | None:
        """Attach a host-verified association without renewing or duplicating the sample."""
        updated = replace(
            evidence, usefulness=usefulness, steps_to_progress=steps_to_progress
        )
        return updated if self.record(updated) else None

    def record(self, evidence: ActionExperience) -> bool:
        numbers = (evidence.created_at, evidence.expires_at)
        costs = (
            evidence.tool_ms,
            evidence.model_ms,
            evidence.input_tokens,
            evidence.output_tokens,
            evidence.steps_to_progress,
        )
        if (
            not all(math.isfinite(value) for value in numbers)
            or not evidence.created_at <= self.clock() < evidence.expires_at
            or not 0 < evidence.expires_at - evidence.created_at <= self.ttl_seconds
            or any(value is not None and (not math.isfinite(value) or value < 0) for value in costs)
            or evidence.usefulness not in {"unknown", "followed_by_read", "followed_by_edit"}
            or (evidence.usefulness != "unknown" and not evidence.success)
        ):
            return False
        return self.store.put(evidence)

    def rank(
        self,
        context: ExperienceContext,
        *,
        eligible: Callable[[ToolAction], bool],
        observed: frozenset[ToolAction] = frozenset(),
        limit: int = 5,
        already_available: Callable[[ToolAction], bool] | None = None,
    ) -> tuple[RankedAction, ...]:
        if not 1 <= limit <= 10:
            raise ValueError("INVALID_ADVICE_LIMIT")
        records = tuple(
            item
            for item in self.store.list(context.scope)
            if item.created_at <= self.clock() < item.expires_at
            and item.expires_at - item.created_at <= self.ttl_seconds
        )
        return rank_experiences(
            records,
            context,
            eligible=eligible,
            observed=observed,
            limit=limit,
            already_available=already_available,
        )
