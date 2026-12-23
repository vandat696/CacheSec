"""Explainable advisory ordering; historical associations are not causal utility estimates."""

import json
from collections import defaultdict
from collections.abc import Callable

from agenticache.contracts import (
    ActionExperience,
    ExperienceContext,
    RankedAction,
    ToolAction,
)
from agenticache.experience.consolidation import totals


def rank_experiences(
    records: tuple[ActionExperience, ...],
    context: ExperienceContext,
    *,
    eligible: Callable[[ToolAction], bool],
    observed: frozenset[ToolAction],
    limit: int,
    already_available: Callable[[ToolAction], bool] | None = None,
) -> tuple[RankedAction, ...]:
    groups = defaultdict(list)
    for record in records:
        if (
            record.context.scope == context.scope
            and record.context.intent == context.intent
            and record.context.stage == context.stage
            and (not context.turn_key or record.context.turn_key != context.turn_key)
            and eligible(record.action)
        ):
            groups[record.action].append(record)
    ranked = []
    latest = {}
    same_focus = set()
    for action, evidence in groups.items():
        latest[action] = max(item.created_at for item in evidence)
        terms = set(context.task_terms)
        similarity = max(
            len(terms & set(item.context.task_terms)) / len(terms | set(item.context.task_terms))
            if terms | set(item.context.task_terms)
            else 0.0
            for item in evidence
        )
        stats = totals(evidence)
        failures, edits, reads = stats.failures, stats.edits, stats.reads
        reasons = []
        deferred = action in observed or bool(already_available and already_available(action))
        if deferred:
            reasons.append("already_observed_current_version")
        if context.focus and any(item.context.focus == context.focus for item in evidence):
            same_focus.add(action)
            reasons.append("historical_same_focus")
        if failures:
            reasons.append("historical_tool_failure")
        if edits:
            reasons.append("historical_read_then_edit")
        if reads:
            reasons.append("historical_discovery_then_read")
        reasons.append("task_quality_unassessed")
        ranked.append(
            RankedAction(
                action,
                stats.observations,
                failures,
                edits,
                reads,
                similarity,
                bool(context.focus)
                and json.loads(action.arguments_json).get("path") == context.focus,
                stats.tool_sum / stats.tool_count if stats.tool_count else None,
                stats.model_sum / stats.model_count if stats.model_count else None,
                stats.model_count,
                stats.steps_sum / stats.steps_count if stats.steps_count else None,
                deferred,
                tuple(reasons),
                stats.recent_ids,
            )
        )
    # Associations such as read->edit do not demonstrate task utility. Do not
    # reward them or their short step distance; unknown quality stays unknown.
    ranked.sort(
        key=lambda item: (
            item.deferred,
            not item.focus_match,
            -item.task_similarity,
            item.failures / item.observations,
            item.action not in same_focus,
            item.mean_tool_ms is None,
            item.mean_tool_ms or 0.0,
            -latest[item.action],
            item.action.name,
            item.action.arguments_json,
        )
    )
    return tuple(ranked[:limit])
