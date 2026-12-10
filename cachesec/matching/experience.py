"""Explainable advisory ordering; historical associations are not causal utility estimates."""

from collections import defaultdict
from collections.abc import Callable
from statistics import mean

from cachesec.contracts import ActionExperience, ExperienceContext, RankedAction, ToolAction


def rank_experiences(
    records: tuple[ActionExperience, ...],
    context: ExperienceContext,
    *,
    eligible: Callable[[ToolAction], bool],
    observed: frozenset[ToolAction],
    limit: int,
) -> tuple[RankedAction, ...]:
    groups = defaultdict(list)
    for record in records:
        if (
            record.context.scope == context.scope
            and record.context.intent == context.intent
            and record.context.stage == context.stage
            and eligible(record.action)
        ):
            groups[record.action].append(record)
    ranked = []
    for action, evidence in groups.items():
        terms = set(context.task_terms)
        similarity = max(
            len(terms & set(item.context.task_terms)) / len(terms | set(item.context.task_terms))
            if terms | set(item.context.task_terms)
            else 0.0
            for item in evidence
        )
        failures = sum(not item.success for item in evidence)
        edits = sum(item.usefulness == "followed_by_edit" for item in evidence)
        reads = sum(item.usefulness == "followed_by_read" for item in evidence)
        steps = [item.steps_to_progress for item in evidence if item.steps_to_progress is not None]
        tool_costs = [item.tool_ms for item in evidence if item.tool_ms is not None]
        model_costs = [item.model_ms for item in evidence if item.model_ms is not None]
        reasons = []
        if action in observed:
            reasons.append("already_observed_current_version")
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
                len(evidence),
                failures,
                edits,
                reads,
                similarity,
                bool(context.focus)
                and any(item.context.focus == context.focus for item in evidence),
                mean(tool_costs) if tool_costs else None,
                mean(model_costs) if model_costs else None,
                len(model_costs),
                mean(steps) if steps else None,
                action in observed,
                tuple(reasons),
                tuple(item.evidence_id for item in evidence[-3:]),
            )
        )
    # Defer already-observed results. Relevance precedes outcome proxies; speed is
    # only a tie-breaker. Missing measurements are never treated as zero cost.
    ranked.sort(
        key=lambda item: (
            item.deferred,
            not item.focus_match,
            -item.task_similarity,
            item.failures / item.observations,
            -(item.followed_by_edit + item.followed_by_read) / item.observations,
            item.mean_steps_to_progress is None,
            item.mean_steps_to_progress or 0.0,
            item.mean_tool_ms is None,
            item.mean_tool_ms or 0.0,
            item.action.name,
            item.action.arguments_json,
        )
    )
    return tuple(ranked[:limit])
