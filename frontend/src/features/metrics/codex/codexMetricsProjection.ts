import type { CodexSession, CodexEvent } from "../../codex-agent/codexModel.ts";
import { codexComparisonRuns, type CodexBranch } from "../../codex-agent/codexComparisonModel.ts";
import { cacheReason } from "../../codex-agent/cacheObservationModel.ts";
import { metricKeys, type CodexBranchMetrics, type CodexMetricRun, type CodexMetricsSession, type MetricStatus } from "./codexMetricsModel.ts";

type Values = Record<string, unknown>;
const number = (value: unknown): number | null => typeof value === "number" && Number.isFinite(value) && value >= 0 ? value : null;
const count = (value: unknown): number | null => number(value) !== null && Number.isSafeInteger(value) ? value as number : null;
const values = (value: unknown): Values => value && typeof value === "object" && !Array.isArray(value) ? value as Values : {};
const text = (value: unknown): string | null => typeof value === "string" && value.length <= 200 ? value : null;
const digest = (value: unknown): string | null => typeof value === "string" && /^sha256:[a-f0-9]{64}$/.test(value) ? value : null;
function status(value: unknown): MetricStatus {
  return ["completed", "failed", "interrupted", "running", "incomplete", "not_started"].includes(String(value))
    ? value as MetricStatus : value === "error" ? "failed" : "incomplete";
}
function unique(events: CodexEvent[], kind: string, key: string) {
  return [...new Map(events.filter(event => event.kind === kind && typeof event.data[key] === "string")
    .map(event => [event.data[key], event])).values()];
}

function branchMetrics(events: CodexEvent[], branch: CodexBranch, summary: Values, ended: boolean, sequence: boolean): CodexBranchMetrics {
  const own = events.filter(event => event.data.branch === branch);
  const started = own.some(event => !["branch_summary", "ready"].includes(event.kind));
  const branchSummary = own.findLast(event => event.kind === "branch_summary")?.data;
  const entries = Array.isArray(summary.branches) ? summary.branches.filter(row => values(row).branch === branch) : [];
  const observed = entries.length === 1 ? values(entries[0]) : values(branchSummary);
  const phaseStatus = observed.status ? status(observed.status) : started ? ended ? "incomplete" : "running" : "not_started";
  const result = {...Object.fromEntries(metricKeys.map(key => [key, null])), status: phaseStatus,
    reasons: {}, testStatus: null, sourceAtStart:digest(observed.workspace_manifest_at_start),
    sourceAtEnd:digest(observed.workspace_manifest_at_end)} as CodexBranchMetrics;
  const modelEvents = unique(own, "model_request", "decision_id");
  const allRequests = own.filter(event => event.kind === "model_request");
  const requests = modelEvents.length === allRequests.length ? modelEvents : [];
  result.experienceOnly = observed.cache_strategy === "experience" ||
    requests.some(event => event.data.match_kind === "experience");
  if (result.experienceOnly && branch === "verified") {
    const outcomes = own.filter(event => event.kind === "advice_turn_outcome");
    if (outcomes.length === 1) {
      const stats = outcomes[0].data;
      result.adviceRequests = count(stats.accepted_requests);
      result.firstChoices = count(stats.first_tool_choices);
      result.matchedChoices = count(stats.matched_first_choices);
    }
  }
  const mapped = {
    requests: "model_requests", attempts: "request_attempts", bypassed: "inference_bypassed", admitted: "admitted",
    durationMs: "duration_ms", cachedToolSucceeded: "cached_tools_succeeded", cachedToolFailed: "cached_tools_failed",
  } as const;
  for (const [key, field] of Object.entries(mapped)) result[key as keyof typeof mapped] = key === "durationMs" ? number(observed[field]) : count(observed[field]);
  result.entriesAtStart = count(observed.cache_entries_at_start);
  const usage = values(observed.usage), timings = values(observed.timings_ms);
  for (const [key, field] of [["inputTokens", "inputTokens"], ["outputTokens", "outputTokens"],
    ["providerCachedTokens", "cachedInputTokens"]] as const) result[key] = count(usage[field]);
  for (const [key, field] of [["verificationMs", "verification_ms"], ["fingerprintMs", "fingerprint_ms"],
    ["lookupMs", "lookup_ms"], ["upstreamMs", "upstream_ms"], ["toolMs", "tool_ms"]] as const) result[key] = number(timings[field]);
  result.adviceMs = number(timings.advice_ms);
  if (requests.length) {
    result.attempts ??= requests.length;
    if (requests.every(event => typeof event.data.model_dispatched === "boolean"))
      result.requests ??= requests.filter(event => event.data.model_dispatched).length;
    result.bypassed ??= requests.filter(event => event.data.cache_outcome === "hit").length;
    if (!result.experienceOnly && branch === "verified" && requests.every(event => ["hit", "miss", "rejected"].includes(String(event.data.cache_outcome)))) {
      result.hits = requests.filter(event => event.data.cache_outcome === "hit").length;
      result.misses = requests.filter(event => event.data.cache_outcome === "miss").length;
      result.rejected = requests.filter(event => event.data.cache_outcome === "rejected").length;
    }
  }
  if (started) {
    const tools = unique(own, "tool_end", "call_id");
    result.toolSucceeded = tools.filter(event => event.data.success === true).length;
    result.toolFailed = tools.filter(event => event.data.success === false).length;
    if (sequence) result.fileSaves = own.filter(event => event.kind === "workspace_saved").length;
  }
  for (const [reason, amount] of Object.entries(values(observed.cache_reasons))) {
    if (count(amount) === null) continue;
    const safe = cacheReason(reason) === "Chưa xác định" ? "unknown" : reason;
    result.reasons[safe] = (result.reasons[safe] ?? 0) + (amount as number);
  }
  const testStatus = observed.test_status;
  if (["passed", "failed", "error", "blocked", "timed_out"].includes(String(testStatus))) result.testStatus = String(testStatus);
  return result;
}

/** Numeric projection only: never includes prompt, source, answers, tool arguments or owner/token. */
export function projectCodexMetrics(session: CodexSession): CodexMetricsSession {
  const ready = session.events.find(event => event.kind === "ready")?.data;
  const runs = session.cacheMode !== "compare" ? singleRuns(session) : codexComparisonRuns(session.events).map((run, index) => {
    const summary = run.summary ?? {};
    const start = run.events.find(event => event.kind === "comparison_start");
    const sequence = summary.comparison_kind === "prompt-sequence" || start?.data.comparison_kind === "prompt-sequence";
    const ended = !!run.summary || ["closed", "error"].includes(session.status);
    const terminal = run.events.findLast(event => event.kind === "turn" && event.data.status !== "inProgress");
    return {
      id: run.id, step: index + 1, kind: sequence ? "sequence" as const : "pair" as const,
      model: text(run.model ?? ready?.model), startedAt: start ? number(start.at * 1000) : null,
      wallDurationMs:number(summary.step_duration_ms),
      status: run.summary ? status(summary.status) : terminal ? status(terminal.data.status) : ended ? "incomplete" as const : "running" as const,
      baselineMatch: typeof (sequence ? summary.sequence_initial_conditions_match : summary.initial_conditions_match) === "boolean"
        ? Boolean(sequence ? summary.sequence_initial_conditions_match : summary.initial_conditions_match) : null,
      stepStatesMatch: typeof summary.step_starting_states_match === "boolean" ? summary.step_starting_states_match : null,
      branches: {
        off: branchMetrics(run.events, "off", summary, ended, sequence),
        verified: branchMetrics(run.events, "verified", summary, ended, sequence),
      },
    };
  });
  return {id: session.id, projectId: text(session.projectId), snapshotId: session.snapshotId,
    sequenceId: text(session.sequenceId), createdAt: session.createdAt, status: session.status,
    cliVersion: text(ready?.cli_version), runs};
}

/** Older single-thread traces carry cumulative usage; derive deltas once per user prompt. */
function singleRuns(session: CodexSession): CodexMetricRun[] {
  const starts = session.events.flatMap((event,index) => event.kind === "user" ? [index] : []);
  let previous: Values | null = {};
  const branch = session.cacheMode === "verified" ? "verified" : "off";
  return starts.map((start,index) => {
    const events = session.events.slice(start, starts[index+1] ?? session.events.length);
    const terminal = events.findLast(event => event.kind === "turn" && event.data.status !== "inProgress");
    const began = events.find(event => event.kind === "turn" && event.data.status === "inProgress");
    const failed = events.some(event => event.kind === "error");
    const ended = !!terminal || failed || session.status === "closed" || session.status === "error";
    const runStatus = failed ? "failed" : terminal ? status(terminal.data.status) : ended ? "incomplete" : "running";
    const total = events.findLast(event => event.kind === "usage")?.data.total;
    const current = total && typeof total === "object" ? values(total) : null;
    const usage: Values = {};
    for (const key of ["inputTokens","outputTokens","cachedInputTokens"]) {
      const value = current ? count(current[key]) : null;
      const before = previous ? count(previous[key] ?? (index === 0 ? 0 : null)) : null;
      if (value !== null && before !== null && value >= before) usage[key] = value-before;
    }
    previous = current;
    const duration = began && terminal && terminal.at >= began.at ? (terminal.at-began.at)*1000 : null;
    const own = events.map(event => ({...event, data:{...event.data, branch}}));
    const summary = {branches:[{branch, status:runStatus, usage, duration_ms:duration}]};
    const observed = branchMetrics(own,branch,summary,ended,false);
    // Without gateway request events the number of dispatched model requests remains unknown.
    const absent = branchMetrics([],branch === "off" ? "verified" : "off",{},true,false);
    return {id:`single-${index+1}`, step:index+1, kind:"single", model:text(session.events.find(event => event.kind === "ready")?.data.model),
      status:runStatus, startedAt:number(events[0].at*1000), wallDurationMs:duration,
      baselineMatch:null, stepStatesMatch:null,
      branches:branch === "off" ? {off:observed,verified:absent} : {off:absent,verified:observed}};
  });
}
