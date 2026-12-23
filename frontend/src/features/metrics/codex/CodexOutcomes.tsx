import { CacheOutcomes } from "../MetricsCharts";
import { cacheCounts, statusLabels, usesExperience, type CodexMetricRow, type MetricStatus } from "./codexMetricsModel";
import type { CodexBranch } from "../../codex-agent/codexComparisonModel";

export function CodexOutcomes({rows, branch}: {rows: CodexMetricRow[]; branch?: CodexBranch}) {
  const phases = branch ? [branch] : ["off", "verified"] as const;
  const statuses: MetricStatus[] = ["completed","failed","interrupted","running","incomplete","not_started"];
  return <section className="metrics-panel codex-outcomes" aria-label={branch === "off" ? "Trạng thái nhánh" : "Kết quả Action Cache"}>
    <div className="metrics-panel-heading"><h2>{branch === "off" ? "Trạng thái thực thi" : "Kết quả Action Cache"}</h2></div>
    {branch !== "off" && !usesExperience(rows) && <CacheOutcomes measured counts={cacheCounts(rows)} />}
    <dl className="codex-status-counts">{statuses.map(state => {
      const count = rows.reduce((n, row) => n + phases.filter(phase => row.branches[phase].status === state).length, 0);
      return <div key={state}><dt>{statusLabels[state]}</dt><dd>{count}</dd></div>;
    })}</dl>
  </section>;
}
