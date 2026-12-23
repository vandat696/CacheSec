import type { CodexEvent } from "./codexModel.ts";

type Values = Record<string, unknown>;
const fields = [
  "model_requests", "inference_bypassed", "admitted",
  "cached_tools_succeeded", "cached_tools_failed", "duration_ms",
];

function sum(values: unknown[]): number | undefined {
  return values.length && values.every(value =>
    typeof value === "number" && Number.isFinite(value) && value >= 0)
    ? (values as number[]).reduce((total, value) => total + value, 0)
    : undefined;
}

/** Missing steps or fields remain unknown, including an unstarted second branch. */
export function sequenceTotals(events: CodexEvent[]): Values | null {
  const summaries = events
    .filter(event => event.kind === "comparison_summary" &&
      event.data.comparison_kind === "prompt-sequence")
    .map(event => event.data);
  if (!summaries.length) return null;
  const branches = (["off", "verified"] as const).map(branch => {
    const rows = summaries.map(summary =>
      (Array.isArray(summary.branches) ? summary.branches as Values[] : [])
        .find(row => row.branch === branch));
    const usage = rows.map(row => row?.usage as Values | null | undefined);
    const timings = rows.map(row => row?.timings_ms as Values | undefined);
    const reasons = rows.map(row => row?.cache_reasons as Values | undefined);
    return {
      branch,
      cache_strategy: rows.some(row => row?.cache_strategy === "experience") ? "experience" : undefined,
      status: rows.every(row => row?.status === "completed") ? "completed" : "incomplete",
      ...Object.fromEntries(fields.map(field => [field, sum(rows.map(row => row?.[field]))])),
      usage: usage.every(value => value != null)
        ? Object.fromEntries(["inputTokens", "outputTokens", "cachedInputTokens"]
          .map(field => [field, sum(usage.map(value => value?.[field]))])) : null,
      timings_ms: Object.fromEntries([
        "verification_ms", "fingerprint_ms", "lookup_ms", "advice_ms", "upstream_ms", "tool_ms",
      ].map(field => [field, sum(timings.map(value => value?.[field]))])),
      cache_reasons: reasons.every(value => value !== undefined)
        ? Object.fromEntries([...new Set(reasons.flatMap(value => Object.keys(value ?? {})))]
          .map(reason => [reason, sum(reasons.map(value => value?.[reason] ?? 0))])) : undefined,
      cache_entries_at_start: rows[0]?.cache_entries_at_start,
      test_status: null,
    };
  });
  return {
    comparison_kind: "sequence-total", branches, steps: summaries.length,
    status: summaries.every(summary => summary.status === "completed") ? "completed" : "incomplete",
    sequence_initial_conditions_match: summaries[0].sequence_initial_conditions_match,
    step_duration_ms: sum(summaries.map(summary => summary.step_duration_ms)),
  };
}
