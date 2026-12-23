import type { CodexBranch } from "../../codex-agent/codexComparisonModel.ts";
import type { ComparisonRow } from "../metricsComparisonModel.ts";

export const metricKeys = [
  "adviceRequests", "matchedChoices", "firstChoices", "adviceMs",
  "requests", "attempts", "bypassed", "admitted", "durationMs",
  "inputTokens", "outputTokens", "providerCachedTokens", "toolSucceeded", "toolFailed",
  "cachedToolSucceeded", "cachedToolFailed", "fileSaves", "verificationMs",
  "fingerprintMs", "lookupMs", "upstreamMs", "toolMs", "hits", "misses", "rejected", "entriesAtStart",
] as const;
export type CodexMetricKey = typeof metricKeys[number];
export type MetricStatus = "completed" | "failed" | "interrupted" | "running" | "incomplete" | "not_started";
export type CodexBranchMetrics = Record<CodexMetricKey, number | null> & {
  status: MetricStatus;
  experienceOnly: boolean;
  reasons: Record<string, number>;
  testStatus: string | null;
  sourceAtStart: string | null;
  sourceAtEnd: string | null;
};
export type CodexMetricRun = {
  id: string;
  step: number;
  kind: "sequence" | "pair" | "single";
  model: string | null;
  status: MetricStatus;
  startedAt: number | null;
  wallDurationMs: number | null;
  baselineMatch: boolean | null;
  stepStatesMatch: boolean | null;
  branches: Record<CodexBranch, CodexBranchMetrics>;
};
export type CodexMetricsSession = {
  id: string;
  projectId: string | null;
  snapshotId: string;
  sequenceId: string | null;
  createdAt: number;
  status: string;
  cliVersion: string | null;
  runs: CodexMetricRun[];
};
export type CodexMetricsFeed = {
  version: 1;
  limit: number;
  sessions: CodexMetricsSession[];
};
export type CodexMetricRow = CodexMetricRun & {
  sessionId: string; projectId: string | null; snapshotId: string; cliVersion: string | null;
};
export type MetricTotal = { value: number | null; observed: number; total: number };
export const statusLabels: Record<MetricStatus, string> = {
  completed: "Hoàn tất", failed: "Lỗi", interrupted: "Đã dừng", running: "Đang chạy",
  incomplete: "Chưa hoàn tất", not_started: "Chưa chạy",
};

export function selectCodexRows(sessions: CodexMetricsSession[], project = "", session = ""): CodexMetricRow[] {
  return sessions.filter(item => (!project || item.projectId === project) && (!session || item.id === session))
    .flatMap(item => item.runs.map(run => ({...run, sessionId: item.id, projectId: item.projectId,
      snapshotId:item.snapshotId,cliVersion:item.cliVersion})))
    .sort((a, b) => (a.startedAt ?? 0) - (b.startedAt ?? 0) || a.sessionId.localeCompare(b.sessionId) || a.step - b.step);
}

/** Totals expose coverage; missing, failed or unstarted branches never become invented zeroes. */
export function metricTotal(rows: CodexMetricRow[], branch: CodexBranch, key: CodexMetricKey): MetricTotal {
  const values = rows.map(row => row.branches[branch][key]).filter((value): value is number =>
    typeof value === "number" && Number.isFinite(value) && value >= 0);
  return {value: values.length ? values.reduce((a, b) => a + b, 0) : null,
    observed: values.length, total: rows.length};
}

export function formatMetric(value: number | null, digits = 0): string {
  return value === null || !Number.isFinite(value) ? "—"
    : value.toLocaleString("vi-VN", {maximumFractionDigits: digits});
}
export function totalText(total: MetricTotal, unit = "count"): string {
  const value = unit === "seconds" && total.value !== null ? total.value / 1000 : total.value;
  const text = formatMetric(value, unit === "seconds" ? 3 : 0);
  return total.observed && total.observed < total.total ? `${text} (${total.observed}/${total.total} bước)` : text;
}

export function usesExperience(rows: CodexMetricRow[]) {
  return rows.some(row => row.branches.verified.experienceOnly || row.branches.off.experienceOnly);
}

export function cacheCounts(rows: CodexMetricRow[]) {
  const values = (["hits", "misses", "rejected"] as const).map(key => metricTotal(rows, "verified", key));
  return rows.length && values.every(total => total.observed === rows.length && total.value !== null)
    ? {hit: values[0].value!, miss: values[1].value!, rejected: values[2].value!} : undefined;
}

export function replacementRate(rows: CodexMetricRow[]): string {
  const attempts = metricTotal(rows, "verified", "attempts");
  const replaced = metricTotal(rows, "verified", "bypassed");
  return attempts.value && replaced.value !== null && attempts.observed === rows.length && replaced.observed === rows.length
    && replaced.value <= attempts.value ? `${formatMetric(replaced.value / attempts.value * 100, 1)}%` : "—";
}

/** Descriptive paired difference only; no silent removal of failed/missing runs. */
export function observedDifference(rows: CodexMetricRow[], key: "requests" | "durationMs" | "tokens"): number | null {
  if (new Set(rows.map(row => row.branches.verified.experienceOnly)).size > 1) return null;
  if (!rows.length || new Set(rows.map(row => row.model)).size !== 1 || !rows[0].model ||
      new Set(rows.map(row => row.projectId)).size !== 1 || new Set(rows.map(row => row.kind)).size !== 1 ||
      rows.some(row => row.status !== "completed" || row.baselineMatch !== true ||
        Object.values(row.branches).some(branch => branch.status !== "completed"))) return null;
  const values = rows.map(row => (["off","verified"] as const).map(phase => {
    const branch = row.branches[phase];
    return key === "tokens" ? branch.inputTokens === null || branch.outputTokens === null ? null
      : branch.inputTokens + branch.outputTokens : branch[key];
  }));
  return values.some(pair => pair.some(value => value === null)) ? null
    : values.reduce((sum,pair) => sum + pair[0]! - pair[1]!, 0);
}

/** First recovery from a measured deficit that holds through the last observed step. */
function recoveryStep(values: (number | null)[]) {
  if (values.includes(null)) return null;
  const lastLoss = values.findLastIndex(value => value !== null && value < 0);
  return lastLoss >= 0 && lastLoss + 1 < values.length ? lastLoss + 2 : null;
}

export function cumulativeDifferences(rows: CodexMetricRow[]) {
  const first = rows[0];
  if (!first?.projectId || rows.some((row, i) =>
    row.kind !== "sequence" || row.sessionId !== first.sessionId || row.step !== i + 1 ||
    row.projectId !== first.projectId || row.model !== first.model || !row.branches.verified.experienceOnly
  )) return null;
  function series(key: "tokens" | "durationMs") {
    let total: number | null = 0;
    const values = rows.map(row => {
      const delta = observedDifference([row], key);
      total = total === null || delta === null ? null : total + delta;
      return total;
    });
    return {values, recovery: recoveryStep(values)};
  }
  return {tokens: series("tokens"), time: series("durationMs")};
}

export function codexComparisonRows(rows: CodexMetricRow[]): ComparisonRow[] {
  const definitions: [CodexMetricKey, string, ComparisonRow["unit"]][] = [
    ["requests", "Request model thực", "lượt"], ["attempts", "Request qua gateway", "lượt"],
    ["bypassed", "Inference được thay", "lượt"], ["durationMs", "Tổng thời gian nhánh", "ms"],
    ["inputTokens", "Token vào", "token"], ["outputTokens", "Token ra", "token"],
    ["providerCachedTokens", "Token cache phía provider", "token"],
    ["toolSucceeded", "Tool thành công", "lượt"], ["toolFailed", "Tool lỗi", "lượt"],
    ["cachedToolSucceeded", "Tool từ cache thành công", "lượt"],
    ["cachedToolFailed", "Tool từ cache lỗi", "lượt"], ["fileSaves", "Lần tự lưu file", "lượt"],
    ["admitted", "Entry được nhận", "lượt"],
  ];
  if (usesExperience(rows)) {
    definitions.push(["adviceRequests", "Request có gợi ý", "lượt"],
      ["firstChoices", "Lựa chọn tool đầu khi có gợi ý", "lượt"],
      ["matchedChoices", "Lựa chọn đầu trùng gợi ý", "lượt"]);
  }
  const exactFields = new Set(["bypassed", "cachedToolSucceeded", "cachedToolFailed", "admitted"]);
  const onlyExperience = rows.length > 0 && rows.every(row =>
    row.branches.verified.experienceOnly || row.branches.off.experienceOnly);
  const result: ComparisonRow[] = definitions.filter(([key]) => !onlyExperience || !exactFields.has(key))
    .map(([key, label, unit]) => ({key, label, unit, preference: null, comparable: false,
    values: Object.fromEntries(([['no-cache', 'off'], ['cache', 'verified']] as const).map(([name, branch]) => {
      const total = metricTotal(rows, branch, key);
      const complete = total.observed === total.total;
      return [name, {value: complete ? total.value : null,
        text: !complete && total.value !== null ? `${totalText(total)} ${unit}` : totalText(total)}];
    })) as ComparisonRow["values"],
  }));
  result.splice(4,0,{
    key:"meanDuration",label:"Thời gian TB / bước có số đo",unit:"ms",preference:null,comparable:false,
    values:Object.fromEntries(([['no-cache','off'],['cache','verified']] as const).map(([name,branch]) => {
      const total=metricTotal(rows,branch,"durationMs");
      const average=total.value === null ? null : total.value/total.observed;
      return [name,{value:null,text:average === null ? "—" : `${formatMetric(average,3)} ms (${total.observed}/${total.total} bước)`}];
    })) as ComparisonRow["values"],
  });
  return result;
}
