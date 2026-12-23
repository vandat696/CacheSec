"""Bounded statistics for completed actions. The newest sample represents task vocabulary."""

from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import replace

from agenticache.contracts import ActionExperience, ExperienceTotals


def totals(records: Iterable[ActionExperience]) -> ExperienceTotals:
    rows = sorted(records, key=lambda item: item.created_at)
    samples = [
        r.totals
        or ExperienceTotals(
            1,
            int(not r.success),
            int(r.usefulness == "followed_by_edit"),
            int(r.usefulness == "followed_by_read"),
            r.tool_ms or 0,
            int(r.tool_ms is not None),
            r.model_ms or 0,
            int(r.model_ms is not None),
            r.steps_to_progress or 0,
            int(r.steps_to_progress is not None),
            r.input_tokens or 0,
            int(r.input_tokens is not None),
            r.output_tokens or 0,
            int(r.output_tokens is not None),
            (r.evidence_id,),
        )
        for r in rows
    ]
    return ExperienceTotals(
        sum(s.observations for s in samples),
        sum(s.failures for s in samples),
        sum(s.edits for s in samples),
        sum(s.reads for s in samples),
        sum(s.tool_sum for s in samples),
        sum(s.tool_count for s in samples),
        sum(s.model_sum for s in samples),
        sum(s.model_count for s in samples),
        sum(s.steps_sum for s in samples),
        sum(s.steps_count for s in samples),
        sum(s.input_sum for s in samples),
        sum(s.input_count for s in samples),
        sum(s.output_sum for s in samples),
        sum(s.output_count for s in samples),
        tuple(key for s in samples for key in s.recent_ids)[-3:],
    )


def completed_groups(
    records: Iterable[ActionExperience],
    turn_key: str,
) -> Iterator[tuple[list[str], ActionExperience]]:
    groups = defaultdict(list)
    for item in records:
        ctx = item.context
        if item.expires_at is not None or (not item.totals and ctx.turn_key != turn_key):
            continue
        key = (ctx.scope, ctx.intent, ctx.stage, ctx.focus, item.action, item.source_digest)
        groups[key].append(item)
    for items in groups.values():
        if all(item.totals for item in items):
            continue
        latest = sorted(items, key=lambda item: item.created_at)[-1]
        yield [item.evidence_id for item in items], replace(latest, totals=totals(items))
