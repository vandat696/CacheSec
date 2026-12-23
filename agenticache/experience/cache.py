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


class ActionExperienceCache:
    """Learn execution evidence and rank suggestions. Never bypass a model or execute tools."""

    def __init__(
        self,
        store: ActionExperienceStore,
        *,
        clock: Callable[[], float],
        ttl_seconds: float | None = None,
    ):
        if ttl_seconds is not None and (not math.isfinite(ttl_seconds) or ttl_seconds <= 0):
            raise ValueError("INVALID_EXPERIENCE_TTL")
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
            expires_at=None if self.ttl_seconds is None else now + self.ttl_seconds,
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
        return updated if self.record(updated, update_only=True) else None

    def _valid_lifetime(self, evidence: ActionExperience, now: float) -> bool:
        if not math.isfinite(evidence.created_at) or not evidence.created_at <= now:
            return False
        expiry = evidence.expires_at
        if expiry is None:
            return self.ttl_seconds is None
        return (
            math.isfinite(expiry)
            and now < expiry
            and (self.ttl_seconds is None or expiry - evidence.created_at <= self.ttl_seconds)
        )

    def record(self, evidence: ActionExperience, *, update_only: bool = False) -> bool:
        costs = (
            evidence.tool_ms,
            evidence.model_ms,
            evidence.input_tokens,
            evidence.output_tokens,
            evidence.steps_to_progress,
        )
        if (
            evidence.totals is not None
            or not self._valid_lifetime(evidence, self.clock())
            or any(value is not None and (not math.isfinite(value) or value < 0) for value in costs)
            or evidence.usefulness not in {"unknown", "followed_by_read", "followed_by_edit"}
            or (evidence.usefulness != "unknown" and not evidence.success)
        ):
            return False
        return self.store.put(evidence, update_only=update_only)

    def finish_turn(self, context: ExperienceContext) -> None:
        if context.turn_key:
            self.store.consolidate(context.scope, context.turn_key)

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
        now = self.clock()
        records = tuple(
            item for item in self.store.list(context.scope) if self._valid_lifetime(item, now)
        )
        return rank_experiences(
            records,
            context,
            eligible=eligible,
            observed=observed,
            limit=limit,
            already_available=already_available,
        )
