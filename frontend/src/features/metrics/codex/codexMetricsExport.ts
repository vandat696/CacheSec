import { metricKeys, type CodexMetricRow, type CodexMetricsFeed } from "./codexMetricsModel.ts";

function cell(value: unknown) {
  let text = value == null ? "" : String(value);
  if (typeof value === "string" && /^[=+\-@\t\r\n]/.test(text)) text = "'" + text;
  return '"' + text.replaceAll('"', '""') + '"';
}
export function metricsCsv(rows: CodexMetricRow[]): string {
  const header = ["session_id","project_id","snapshot_id","cli_version","run_id","step","model","kind","run_status","wall_duration_ms","baseline_match","branch","branch_status","source_at_start","source_at_end","experience_only",...metricKeys];
  return [header.map(cell).join(","), ...rows.flatMap(row => (["off","verified"] as const).map(branch => [
    row.sessionId,row.projectId,row.snapshotId,row.cliVersion,row.id,row.step,row.model,row.kind,row.status,row.wallDurationMs,row.baselineMatch,branch,
    row.branches[branch].status,row.branches[branch].sourceAtStart,row.branches[branch].sourceAtEnd,row.branches[branch].experienceOnly,...metricKeys.map(key => row.branches[branch][key]),
  ].map(cell).join(",")))].join("\r\n");
}
export function exportCodexMetrics(format: "json" | "csv", rows: CodexMetricRow[], feed: CodexMetricsFeed, project: string, session: string, model = "") {
  const payload = format === "csv" ? "\ufeff" + metricsCsv(rows) : JSON.stringify({
    kind:"cachesec-codex-metrics",version:1,exportedAt:new Date().toISOString(),
    scope:{project:project || null,session:session || null,model:model || null,limit:feed.limit},
    measurement:"technical-demo",rows,
  }, null, 2);
  const url = URL.createObjectURL(new Blob([payload], {type:format === "csv" ? "text/csv;charset=utf-8" : "application/json"}));
  const anchor = document.createElement("a");
  anchor.href = url; anchor.download = `cachesec-codex-metrics.${format}`; anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
